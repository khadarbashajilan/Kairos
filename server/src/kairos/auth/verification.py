"""Register accounts and verify their email addresses with a one-time code."""

import logging
from hmac import compare_digest, digest
from secrets import randbelow
from smtplib import SMTPException
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from kairos.auth.password_reset_mail import send_code_email
from kairos.auth.schemas import Account, Login, Registration
from kairos.auth.service import authenticate_account, insert_account
from kairos.config import PasswordResetDelivery


logger = logging.getLogger(__name__)

# One code a minute and five in 24 hours. No row is returned when either limit applies.
_ISSUE_CODE = text("""
    INSERT INTO email_verifications AS v
        (user_id, code_hash, expires_at, attempts, sent_at, window_started_at, sends)
    VALUES (:user_id, :code_hash, now() + interval '10 minutes', 0, now(), now(), 1)
    ON CONFLICT (user_id) DO UPDATE SET
        code_hash = excluded.code_hash,
        expires_at = excluded.expires_at,
        attempts = 0,
        sent_at = now(),
        window_started_at = CASE WHEN v.window_started_at <= now() - interval '24 hours'
            THEN now() ELSE v.window_started_at END,
        sends = CASE WHEN v.window_started_at <= now() - interval '24 hours'
            THEN 1 ELSE v.sends + 1 END
    WHERE v.sent_at <= now() - interval '1 minute'
        AND (v.window_started_at <= now() - interval '24 hours' OR v.sends < 5)
    RETURNING user_id
""")
# Counting the attempt and reading the code in one statement stops parallel guesses.
_USE_ATTEMPT = text("""
    UPDATE email_verifications SET attempts = attempts + 1
    WHERE user_id = :user_id AND attempts < 5 AND expires_at > now()
    RETURNING code_hash
""")
_MARK_VERIFIED = text("UPDATE users SET email_verified_at = now() WHERE id = :user_id")
_DELETE_CODE = text("DELETE FROM email_verifications WHERE user_id = :user_id")
# A code that never left can be requested again at once. It still counts towards the daily limit.
_ALLOW_RETRY = text("""
    UPDATE email_verifications SET sent_at = now() - interval '1 minute' WHERE user_id = :user_id
""")


def _code_hash(signing_key: bytes, user_id: UUID, code: str) -> bytes:
    """Key the hash so that stored values cannot be matched to codes without the key."""
    return digest(signing_key, b"kairos:verify-email:" + user_id.bytes + code.encode(), "sha256")


def _issue_code(connection: Connection, user_id: UUID, signing_key: bytes) -> str | None:
    """Store a new code and return it, or None if a send limit applies."""
    code = f"{randbelow(1_000_000):06d}"
    issued = connection.execute(
        _ISSUE_CODE, {"user_id": user_id, "code_hash": _code_hash(signing_key, user_id, code)}
    ).scalar_one_or_none()
    return None if issued is None else code


def _deliver_code(engine: Engine, account: Account, code: str, delivery: PasswordResetDelivery) -> None:
    """Email a committed code. A delivery failure is logged and allows an immediate retry."""
    try:
        send_code_email(delivery.smtp, account.email, code)
    except (OSError, SMTPException) as error:
        logger.error("Verification email delivery failed (%s).", type(error).__name__)
        with engine.begin() as connection:
            connection.execute(_ALLOW_RETRY, {"user_id": account.id})


def create_account(
    engine: Engine, registration: Registration, delivery: PasswordResetDelivery
) -> Account | None:
    """Save an unverified account and email its code. Return None for a duplicate email."""
    with engine.begin() as connection:
        account = insert_account(connection, registration)
        if account is None:
            return None
        code = _issue_code(connection, account.id, delivery.signing_key)
    _deliver_code(engine, account, code, delivery)
    return account


def resend_code(engine: Engine, login: Login, delivery: PasswordResetDelivery) -> bool | None:
    """Email a new code to the owner of these credentials.

    Return None for wrong credentials and False if a send limit applies.
    An already verified account needs no code.
    """
    authenticated = authenticate_account(engine, login)
    if authenticated is None:
        return None
    account, _, verified = authenticated
    if verified:
        return True
    with engine.begin() as connection:
        code = _issue_code(connection, account.id, delivery.signing_key)
    if code is None:
        return False
    _deliver_code(engine, account, code, delivery)
    return True


def verify_email(engine: Engine, login: Login, code: str, signing_key: bytes) -> bool | None:
    """Verify the account if the code matches. Return None for wrong credentials."""
    authenticated = authenticate_account(engine, login)
    if authenticated is None:
        return None
    account, _, verified = authenticated
    if verified:
        return True
    # A wrong code returns normally, so the attempt it used is committed.
    with engine.begin() as connection:
        stored = connection.execute(_USE_ATTEMPT, {"user_id": account.id}).scalar_one_or_none()
        if stored is None or not compare_digest(stored, _code_hash(signing_key, account.id, code)):
            return False
        connection.execute(_MARK_VERIFIED, {"user_id": account.id})
        connection.execute(_DELETE_CODE, {"user_id": account.id})
    return True
