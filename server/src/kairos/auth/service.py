"""Account persistence, password verification, and login session creation."""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe

import jwt
from pwdlib import PasswordHash
from sqlalchemy import text
from sqlalchemy.engine import Engine

from kairos.auth.schemas import Account, Login, Registration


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
_REVOKE_SESSION = text("DELETE FROM auth_sessions WHERE token_hash = :token_hash")
_INSERT_SESSION = text("""
    INSERT INTO auth_sessions (token_hash, user_id, expires_at)
    VALUES (:token_hash, :user_id, :expires_at)
""")


@dataclass(frozen=True)
class LoginSession:
    account: Account
    token: str = field(repr=False)


def create_account(engine: Engine, registration: Registration) -> Account | None:
    """Save a new account with a hashed password or return None for a duplicate email."""
    values = {
        "email": registration.email,
        "time_zone": registration.time_zone,
        "password_hash": _password_hasher.hash(registration.password.get_secret_value()),
    }

    with engine.begin() as connection:
        account = connection.execute(_INSERT_ACCOUNT, values).mappings().one_or_none()
        if account is None:
            return None

        # Validate before committing so a failed response model rolls back the insert.
        return Account.model_validate(account)


def _authenticate_account(engine: Engine, login: Login) -> Account | None:
    """Return the public account details only when the stored password matches."""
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

    return Account.model_validate(account_row)


def create_login_session(
    engine: Engine,
    login: Login,
    *,
    ttl_seconds: int,
    signing_key: bytes,
    previous_token: str | None,
) -> LoginSession | None:
    """Issue and store a session after authentication, replacing the presented session."""
    account = _authenticate_account(engine, login)
    if account is None:
        return None

    issued_at = datetime.now(UTC).replace(microsecond=0)
    expires_at = issued_at + timedelta(seconds=ttl_seconds)
    claims = {
        "iss": "kairos",
        "aud": "kairos-web",
        "sub": str(account.id),
        "iat": issued_at,
        "exp": expires_at,
        "jti": token_urlsafe(16),
    }
    token = jwt.encode(claims, signing_key, algorithm="HS256")

    # Roll back revocation if inserting the replacement session fails.
    with engine.begin() as connection:
        if previous_token:
            previous_token_hash = sha256(previous_token.encode()).digest()
            connection.execute(_REVOKE_SESSION, {"token_hash": previous_token_hash})
        connection.execute(
            _INSERT_SESSION,
            {
                "token_hash": sha256(token.encode()).digest(),
                "user_id": account.id,
                "expires_at": expires_at,
            },
        )

    return LoginSession(account=account, token=token)
