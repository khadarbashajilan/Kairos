"""Queue requests and redeem expiring, single-use password reset tokens."""

from hmac import compare_digest, digest
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.engine import Engine

from kairos.auth.schemas import PasswordReset
from kairos.auth.service import hash_password, lock_account_password


_QUEUE_RESET = text("""
    INSERT INTO password_resets (user_id, nonce, expires_at, delivery_pending)
    SELECT id, :nonce, now() + interval '30 minutes', true FROM users WHERE email = :email
    ON CONFLICT (user_id) DO UPDATE SET
        nonce = excluded.nonce, expires_at = excluded.expires_at,
        delivery_pending = excluded.delivery_pending, delivery_lease_until = NULL
    WHERE password_resets.expires_at <= clock_timestamp()
""")
_FIND_RESET = text("""
    SELECT user_id FROM password_resets
    WHERE nonce = :nonce AND expires_at > clock_timestamp()
""")
_CONSUME_RESET = text("""
    DELETE FROM password_resets
    WHERE user_id = :user_id AND nonce = :nonce AND expires_at > clock_timestamp()
    RETURNING user_id
""")
_UPDATE_PASSWORD = text("UPDATE users SET password_hash = :password_hash WHERE id = :user_id")
_REVOKE_SESSIONS = text("DELETE FROM auth_sessions WHERE user_id = :user_id")


def queue_password_reset(engine: Engine, email: str) -> None:
    """Keep one active request per account, including when requests arrive concurrently."""
    with engine.begin() as connection:
        connection.execute(_QUEUE_RESET, {"email": email, "nonce": uuid4()})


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
    return True
