"""Shared browser session expectations and database queries."""

from secrets import token_hex

from sqlalchemy import text

from app import app


LOGIN = "/api/auth/login"
ME = "/api/auth/me"
ORIGIN = "https://kairos.test"
COOKIE = "__Host-kairos_session"
TTL_SECONDS = 3600
SIGNING_KEY = token_hex(32)


def session_hashes(email: str) -> set[bytes]:
    """Read the stored session token digests for an account."""
    with app.state.engine.connect() as connection:
        return set(connection.execute(text("""
            SELECT auth_sessions.token_hash FROM auth_sessions
            JOIN users ON users.id = auth_sessions.user_id
            WHERE users.email = :email
        """), {"email": email.lower()}).scalars())


def mark_verified(email: str) -> None:
    """Verify an account directly, for tests of behaviour after verification."""
    with app.state.engine.begin() as connection:
        connection.execute(
            text("UPDATE users SET email_verified_at = now() WHERE email = :email"),
            {"email": email.lower()},
        )
