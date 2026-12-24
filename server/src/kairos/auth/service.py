"""Account persistence, password verification, and session management."""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

import jwt
from pydantic import SecretStr
from pwdlib import PasswordHash
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from kairos.auth.schemas import Account, Login, Registration


_SESSION_ISSUER = "kairos"
_SESSION_AUDIENCE = "kairos-web"
_SESSION_ALGORITHM = "HS256"

_password_hasher = PasswordHash.recommended()
# Keep password verification work similar when no stored hash is available.
_dummy_password_hash = _password_hasher.hash(token_urlsafe(32))
_INSERT_ACCOUNT = text("""
    INSERT INTO users (email, time_zone, password_hash)
    VALUES (:email, :time_zone, :password_hash)
    ON CONFLICT (email) DO NOTHING
    RETURNING id, email, time_zone
""")
_FIND_ACCOUNT = text("""
    SELECT id, email, time_zone, password_hash
    FROM users WHERE email = :email
""")
_READ_ACCOUNT = text("SELECT id, email, time_zone FROM users WHERE id = :id")
_LOCK_ACCOUNT_PASSWORD = text("""
    SELECT password_hash FROM users WHERE id = :user_id FOR NO KEY UPDATE
""")
_REVOKE_SESSION = text("DELETE FROM auth_sessions WHERE token_hash = :token_hash")
_DELETE_EXPIRED_SESSIONS = text("""
    DELETE FROM auth_sessions WHERE user_id = :user_id AND expires_at <= now()
""")
_INSERT_SESSION = text("""
    INSERT INTO auth_sessions (token_hash, user_id, expires_at)
    VALUES (:token_hash, :user_id, :expires_at)
""")


@dataclass(frozen=True)
class LoginSession:
    account: Account
    token: str = field(repr=False)


def hash_password(password: SecretStr) -> str:
    """Return a password hash suitable for storing with the account."""
    return _password_hasher.hash(password.get_secret_value())


def create_account(engine: Engine, registration: Registration) -> Account | None:
    """Save a new account with a hashed password or return None for a duplicate email."""
    values = {
        "email": registration.email,
        "time_zone": registration.time_zone,
        "password_hash": hash_password(registration.password),
    }

    with engine.begin() as connection:
        account = connection.execute(_INSERT_ACCOUNT, values).mappings().one_or_none()
        if account is None:
            return None

        # Validate before committing so a failed response model rolls back the insert.
        return Account.model_validate(account)


def read_account(engine: Engine, account_id: UUID) -> Account | None:
    """Return the account's public details, or None if it no longer exists."""
    with engine.connect() as connection:
        account = connection.execute(_READ_ACCOUNT, {"id": account_id}).mappings().one_or_none()
    return None if account is None else Account.model_validate(account)


def lock_account_password(connection: Connection, user_id: UUID) -> str | None:
    """Serialize session creation with password changes for the same account."""
    return connection.execute(_LOCK_ACCOUNT_PASSWORD, {"user_id": user_id}).scalar_one_or_none()


def _authenticate_account(engine: Engine, login: Login) -> tuple[Account, str] | None:
    """Return the account and verified hash so session creation can recheck it."""
    with engine.connect() as connection:
        result = connection.execute(_FIND_ACCOUNT, {"email": login.email})
        account_row = result.mappings().one_or_none()

    stored_hash = account_row["password_hash"] if account_row is not None else None
    hash_to_verify = _dummy_password_hash if stored_hash is None else stored_hash
    password_matches = _password_hasher.verify(
        login.password.get_secret_value(), hash_to_verify
    )
    if account_row is None or stored_hash is None or not password_matches:
        return None

    return Account.model_validate(account_row), stored_hash


def resolve_session_account_id(engine: Engine, token: str, signing_key: bytes) -> UUID | None:
    """Resolve a signed cookie only while its matching database session is active."""
    try:
        claims = jwt.decode(
            token, signing_key, algorithms=[_SESSION_ALGORITHM],
            issuer=_SESSION_ISSUER, audience=_SESSION_AUDIENCE,
            options={"require": ["iss", "aud", "sub", "iat", "exp", "jti"]},
        )
        subject = UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None

    with engine.connect() as connection:
        return connection.execute(text("""
            SELECT user_id FROM auth_sessions
            WHERE token_hash = :token_hash AND user_id = :subject AND expires_at > now()
        """), {"token_hash": sha256(token.encode()).digest(), "subject": subject}).scalar_one_or_none()


def _delete_session(connection: Connection, token: str) -> None:
    token_hash = sha256(token.encode()).digest()
    connection.execute(_REVOKE_SESSION, {"token_hash": token_hash})


def revoke_session(engine: Engine, token: str) -> None:
    """Delete the session for the presented token, if it still exists."""
    with engine.begin() as connection:
        _delete_session(connection, token)


def create_login_session(
    engine: Engine,
    login: Login,
    *,
    ttl_seconds: int,
    signing_key: bytes,
    previous_token: str | None,
) -> LoginSession | None:
    """Issue and store a session after authentication.

    Replaces the presented session and removes the account's expired ones.
    """
    authenticated = _authenticate_account(engine, login)
    if authenticated is None:
        return None
    account, verified_hash = authenticated

    issued_at = datetime.now(UTC).replace(microsecond=0)
    expires_at = issued_at + timedelta(seconds=ttl_seconds)
    claims = {
        "iss": _SESSION_ISSUER,
        "aud": _SESSION_AUDIENCE,
        "sub": str(account.id),
        "iat": issued_at,
        "exp": expires_at,
        "jti": token_urlsafe(16),
    }
    token = jwt.encode(claims, signing_key, algorithm=_SESSION_ALGORITHM)

    # Roll back revocation if inserting the replacement session fails.
    with engine.begin() as connection:
        if lock_account_password(connection, account.id) != verified_hash:
            return None
        if previous_token:
            _delete_session(connection, previous_token)
        connection.execute(_DELETE_EXPIRED_SESSIONS, {"user_id": account.id})
        connection.execute(
            _INSERT_SESSION,
            {
                "token_hash": sha256(token.encode()).digest(),
                "user_id": account.id,
                "expires_at": expires_at,
            },
        )

    return LoginSession(account=account, token=token)
