"""Send queued password reset links over SMTP from a scheduled command."""

import logging
from email.message import EmailMessage
from html import escape
from smtplib import SMTPException, SMTP_SSL
from ssl import create_default_context

from sqlalchemy import text
from sqlalchemy.engine import Engine

from kairos.auth.password_reset import make_reset_token
from kairos.config import (
    SMTP_TIMEOUT_SECONDS,
    PasswordResetDelivery,
    SMTPSettings,
    Settings,
)
from kairos.db import check_database_schema, create_database_engine


logger = logging.getLogger(__name__)
_DELETE_EXPIRED = text("DELETE FROM password_resets WHERE expires_at <= clock_timestamp()")
_CLAIM_DELIVERY = text("""
    WITH pending AS (
        SELECT user_id, nonce
        FROM password_resets
        WHERE delivery_pending AND expires_at > now()
          AND (delivery_lease_until IS NULL OR delivery_lease_until <= now())
        ORDER BY expires_at, user_id
        LIMIT 1
        FOR UPDATE SKIP LOCKED
    )
    UPDATE password_resets AS reset
    SET delivery_lease_until = now() + interval '2 minutes'
    FROM pending JOIN users ON users.id = pending.user_id
    WHERE reset.user_id = pending.user_id
    RETURNING pending.nonce, users.email, reset.delivery_lease_until
""")
_MARK_DELIVERED = text("""
    UPDATE password_resets SET delivery_pending = false, delivery_lease_until = NULL
    WHERE nonce = :nonce AND delivery_lease_until = :lease_until
""")
_DELETE_FAILED_DELIVERY = text("""
    DELETE FROM password_resets WHERE nonce = :nonce AND delivery_lease_until = :lease_until
""")


def send_reset_email(settings: SMTPSettings, recipient: str, reset_url: str) -> None:
    """Send plain-text and HTML reset links through the configured TLS relay."""
    message = EmailMessage()
    message["From"] = settings.sender
    message["To"] = recipient
    message["Subject"] = "Reset your Kairos password"
    instructions = (
        "This link can be used once and expires 30 minutes after your request. "
        "If you didn't request a reset, you can ignore this email."
    )
    message.set_content(f"Reset your Kairos password:\n\n{reset_url}\n\n{instructions}\n")
    message.add_alternative(
        f'<p><a href="{escape(reset_url)}">Reset your Kairos password</a></p>'
        f"<p>{instructions}</p>",
        subtype="html",
    )
    with SMTP_SSL(
        settings.host,
        settings.port,
        timeout=SMTP_TIMEOUT_SECONDS,
        context=create_default_context(),
    ) as smtp:
        smtp.login(settings.username, settings.password.get_secret_value())
        smtp.send_message(message)


def deliver_pending_resets(engine: Engine, delivery: PasswordResetDelivery) -> bool:
    """Deliver available requests, reclaiming any abandoned delivery leases."""
    with engine.begin() as connection:
        connection.execute(_DELETE_EXPIRED)

    all_delivered = True
    while True:
        with engine.begin() as connection:
            pending = connection.execute(_CLAIM_DELIVERY).one_or_none()
        if pending is None:
            break

        claim = {"nonce": pending.nonce, "lease_until": pending.delivery_lease_until}
        token = make_reset_token(pending.nonce, delivery.signing_key)
        try:
            send_reset_email(delivery.smtp, pending.email, f"{delivery.reset_page_url}#token={token}")
        except (OSError, SMTPException) as error:
            logger.error("Password reset email delivery failed (%s).", type(error).__name__)
            result_statement = _DELETE_FAILED_DELIVERY
            all_delivered = False
        else:
            result_statement = _MARK_DELIVERED
        # A delayed worker must only finalize its own claim.
        with engine.begin() as connection:
            connection.execute(result_statement, claim)
    return all_delivered


def main() -> int:
    """Run the scheduled mailer and return 1 if any attempted delivery failed."""
    settings = Settings()
    delivery = settings.get_password_reset_delivery()
    if delivery is None:
        raise SystemExit(
            "Configure the allowed origin and the auth signing key first."
        )

    engine = create_database_engine(
        settings, statement_timeout_ms=settings.database_statement_timeout_ms
    )
    try:
        check_database_schema(engine)
        success = deliver_pending_resets(engine, delivery)
    finally:
        engine.dispose()
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
