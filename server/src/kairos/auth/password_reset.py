"""Issue and redeem expiring, single-use password reset tokens."""

import logging
from hmac import compare_digest, digest
from smtplib import SMTPException
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.engine import Engine

from kairos.auth.password_reset_mail import send_reset_email
from kairos.auth.schemas import PasswordReset
from kairos.auth.service import hash_password, lock_account_password
from kairos.config import PasswordResetDelivery


logger = logging.getLogger(__name__)

_ISSUE_RESET = text("""
    INSERT INTO password_resets (user_id, nonce, expires_at)
    SELECT id, :nonce, now() + interval '30 minutes' FROM users WHERE email = :email
    ON CONFLICT (user_id) DO UPDATE SET
        nonce = excluded.nonce, expires_at = excluded.expires_at
    WHERE password_resets.expires_at <= clock_timestamp()
    RETURNING nonce
""")
_FIND_RESET = text("""
    SELECT user_id FROM password_resets
    WHERE nonce = :nonce AND expires_at > clock_timestamp()
""")
_VERIFY_EMAIL = text("""
    UPDATE users SET email_verified_at = COALESCE(email_verified_at, now()) WHERE id = :user_id
""")
_CONSUME_RESET = text("""
    DELETE FROM password_resets
    WHERE user_id = :user_id AND nonce = :nonce AND expires_at > clock_timestamp()
    RETURNING user_id
""")
_UPDATE_PASSWORD = text("UPDATE users SET password_hash = :password_hash WHERE id = :user_id")
_REVOKE_SESSIONS = text("DELETE FROM auth_sessions WHERE user_id = :user_id")


def request_password_reset(engine: Engine, email: str, delivery: PasswordResetDelivery) -> None:
    """Commit one active reset per account before contacting the SMTP relay."""
    with engine.begin() as connection:
        nonce = connection.execute(
            _ISSUE_RESET, {"email": email, "nonce": uuid4()}
        ).scalar_one_or_none()
    if nonce is None:
        return

    token = make_reset_token(nonce, delivery.signing_key)
    try:
        send_reset_email(delivery.smtp, email, f"{delivery.reset_page_url}#token={token}")
    except (OSError, SMTPException) as error:
        # Keep the public response generic and allow a fresh request.
        logger.error("Password reset email delivery failed (%s).", type(error).__name__)
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM password_resets WHERE nonce = :nonce"), {"nonce": nonce}
            )


def make_reset_token(nonce: UUID, signing_key: bytes) -> str:
    """Sign a nonce for password recovery using the shared authentication key."""
    signature = digest(signing_key, b"kairos:password-reset:" + nonce.bytes, "sha256")
    return nonce.hex + signature.hex()


def reset_password(engine: Engine, reset: PasswordReset, signing_key: bytes) -> bool:
    """Consume a valid token, update the password, and revoke sessions in one transaction."""
    token = reset.token.get_secret_value()
    nonce = UUID(hex=token[:32])
    if not compare_digest(make_reset_token(nonce, signing_key), token):
        return False

    with engine.connect() as connection:
        user_id = connection.execute(_FIND_RESET, {"nonce": nonce}).scalar_one_or_none()
    if user_id is None:
        return False

    # Hash outside the transaction, then recheck expiry and single use under the account lock.
    password_hash = hash_password(reset.password)
    with engine.begin() as connection:
        lock_account_password(connection, user_id)
        consumed = connection.execute(
            _CONSUME_RESET, {"user_id": user_id, "nonce": nonce}
        ).scalar_one_or_none()
        if consumed is None:
            return False
        connection.execute(_UPDATE_PASSWORD, {"user_id": user_id, "password_hash": password_hash})
        connection.execute(_REVOKE_SESSIONS, {"user_id": user_id})
        connection.execute(_VERIFY_EMAIL, {"user_id": user_id})
    return True
