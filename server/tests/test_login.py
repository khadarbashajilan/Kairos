"""Integration tests for login, session cookies, and session rotation."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from hashlib import sha256
from http.cookies import SimpleCookie
from secrets import token_hex, token_urlsafe
from unittest.mock import patch
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from pydantic import ValidationError
from sqlalchemy import text

from app import app
from kairos.config import SMTPSettings, Settings


LOGIN = "/api/auth/login"
ORIGIN = "https://kairos.test"
COOKIE = "__Host-kairos_session"
TTL_SECONDS = 3600
SIGNING_KEY = token_hex(32)


@pytest.fixture
def client(database_env: None, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Start the app with an HTTPS origin, signing key, and short session lifetime."""
    monkeypatch.setenv("AUTH_ALLOWED_ORIGIN", ORIGIN)
    monkeypatch.setenv("AUTH_JWT_SIGNING_KEY", SIGNING_KEY)
    monkeypatch.setenv("AUTH_SESSION_TTL_SECONDS", str(TTL_SECONDS))
    with TestClient(app, base_url=ORIGIN) as client:
        yield client


@pytest.fixture
def credentials(
    client: TestClient, delete_test_account: Callable[[str], None]
) -> Iterator[dict[str, str]]:
    """Register a fresh account and remove it after the login test."""
    payload = {
        "email": f"login-{uuid4().hex}@example.com".upper(),
        "password": " login-test-password1! ",
    }
    try:
        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 201, response.text
        yield payload
    finally:
        delete_test_account(payload["email"])


def session_hashes(email: str) -> set[bytes]:
    """Read the stored session token digests for an account."""
    with app.state.engine.connect() as connection:
        return set(connection.execute(text("""
            SELECT auth_sessions.token_hash FROM auth_sessions
            JOIN users ON users.id = auth_sessions.user_id
            WHERE users.email = :email
        """), {"email": email.lower()}).scalars())


def test_login_sets_cookie_after_storing_session(
    client: TestClient, credentials: dict[str, str]
) -> None:
    """Verify the cookie JWT belongs to the account and matches a stored session."""
    before = datetime.now(UTC)
    response = client.post(LOGIN, json=credentials, headers={"Origin": ORIGIN})
    after = datetime.now(UTC)

    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    account = response.json()
    assert set(account) == {"id", "email", "time_zone"}
    assert account["email"] == credentials["email"].lower()
    assert account["time_zone"] == "Asia/Kolkata"

    cookie = SimpleCookie(response.headers["set-cookie"])[COOKIE]
    assert cookie["secure"] and cookie["httponly"]
    assert cookie["path"] == "/" and not cookie["domain"]
    assert cookie["samesite"] == "lax"
    assert int(cookie["max-age"]) == TTL_SECONDS
    assert cookie.value not in response.text

    claims = jwt.decode(
        cookie.value,
        bytes.fromhex(SIGNING_KEY),
        algorithms=["HS256"],
        issuer="kairos",
        audience="kairos-web",
        options={"require": ["iss", "aud", "sub", "iat", "exp", "jti"]},
    )
    assert claims["sub"] == account["id"]
    assert int(before.timestamp()) <= claims["iat"] <= int(after.timestamp())
    assert claims["exp"] - claims["iat"] == TTL_SECONDS
    assert claims["jti"]

    with app.state.engine.connect() as connection:
        session = connection.execute(text("""
            SELECT user_id, expires_at FROM auth_sessions WHERE token_hash = :token_hash
        """), {"token_hash": sha256(cookie.value.encode()).digest()}).one()

    assert str(session.user_id) == account["id"]
    assert session.expires_at == datetime.fromtimestamp(claims["exp"], UTC)


def test_existing_password_can_still_sign_in(
    client: TestClient, credentials: dict[str, str]
) -> None:
    """Allow a password stored before the registration rules changed."""
    password = "legacyaccountpassword"
    password_hash = PasswordHash.recommended().hash(password)
    email = credentials["email"].lower()
    with app.state.engine.begin() as connection:
        connection.execute(
            text("UPDATE users SET password_hash = :password_hash WHERE email = :email"),
            {"email": email, "password_hash": password_hash},
        )

    response = client.post(LOGIN, json={"email": email, "password": password}, headers={"Origin": ORIGIN})

    assert response.status_code == 200, response.text
    assert response.json()["email"] == email


def test_startup_rejects_login_configuration_without_a_key(smtp_settings: SMTPSettings) -> None:
    """Reject startup when an allowed login origin has no signing key."""
    settings = Settings(
        database_url="postgresql+psycopg://localhost/kairos_test",
        auth_allowed_origin=ORIGIN,
        auth_jwt_signing_key=None,
        smtp=smtp_settings,
        _env_file=None,
    )

    with (
        patch("app.Settings", return_value=settings),
        pytest.raises(RuntimeError, match="Set AUTH_JWT_SIGNING_KEY"),
        TestClient(app),
    ):
        pass


def test_settings_reject_and_redact_a_malformed_signing_key(smtp_settings: SMTPSettings) -> None:
    """Report an invalid key format without including the key in the error."""
    invalid_key = "invalid-test-key"
    with pytest.raises(ValidationError, match="64 hexadecimal characters") as raised:
        Settings(
            database_url="postgresql+psycopg://localhost/kairos_test",
            auth_jwt_signing_key=invalid_key,
            smtp=smtp_settings,
            _env_file=None,
        )

    assert invalid_key not in str(raised.value)


@pytest.mark.parametrize("failure", ["wrong-password", "unknown-email", "no-password"])
def test_invalid_credentials_create_no_session(
    client: TestClient, credentials: dict[str, str], failure: str
) -> None:
    """Give credential failures the same response and create no session."""
    payload = credentials.copy()
    if failure == "wrong-password":
        payload["password"] = credentials["password"].strip()
    elif failure == "unknown-email":
        payload["email"] = f"missing-{uuid4().hex}@example.com"
    else:
        with app.state.engine.begin() as connection:
            connection.execute(
                text("UPDATE users SET password_hash = NULL WHERE email = :email"),
                {"email": payload["email"].lower()},
            )

    response = client.post(LOGIN, json=payload, headers={"Origin": ORIGIN})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password."}
    assert "set-cookie" not in response.headers
    assert session_hashes(credentials["email"]) == set()


@pytest.mark.parametrize("origin", [None, "null", "https://untrusted.test"])
def test_untrusted_origin_cannot_create_session(
    client: TestClient, credentials: dict[str, str], origin: str | None
) -> None:
    """Reject missing and untrusted origins before creating a session."""
    headers = {"Origin": origin} if origin is not None else {}
    response = client.post(LOGIN, json=credentials, headers=headers)

    assert response.status_code == 403
    assert "set-cookie" not in response.headers
    assert session_hashes(credentials["email"]) == set()


def test_login_validation_redacts_password(client: TestClient, credentials: dict[str, str]) -> None:
    """Report an invalid password length without echoing the submitted password."""
    invalid_password = "secret" * 22
    response = client.post(
        LOGIN, json={**credentials, "password": invalid_password}, headers={"Origin": ORIGIN}
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "password"]
    assert invalid_password not in response.text
    assert "set-cookie" not in response.headers
    assert session_hashes(credentials["email"]) == set()


def test_login_replaces_only_the_presented_session(
    client: TestClient, credentials: dict[str, str]
) -> None:
    """Replace the session in the request cookie and preserve the other device's session."""
    headers = {"Origin": ORIGIN}
    first_device = client.post(LOGIN, json=credentials, headers=headers)
    assert first_device.status_code == 200
    old_token = first_device.cookies[COOKIE]
    client.cookies.clear()
    second_device = client.post(LOGIN, json=credentials, headers=headers)
    assert second_device.status_code == 200
    other_token = second_device.cookies[COOKIE]
    client.cookies.clear()
    client.cookies.set(COOKIE, old_token, domain="kairos.test", path="/")

    replaced = client.post(LOGIN, json=credentials, headers=headers)

    assert replaced.status_code == 200
    assert replaced.cookies[COOKIE] not in {old_token, other_token}
    assert session_hashes(credentials["email"]) == {
        sha256(replaced.cookies[COOKIE].encode()).digest(),
        sha256(other_token.encode()).digest(),
    }


def test_login_replaces_a_pre_jwt_session(
    client: TestClient, credentials: dict[str, str]
) -> None:
    """Allow a legacy token to identify the session that login replaces."""
    old_token = token_urlsafe(32)
    with app.state.engine.begin() as connection:
        connection.execute(text("""
            INSERT INTO auth_sessions (token_hash, user_id, expires_at)
            SELECT :token_hash, id, now() + interval '1 hour' FROM users WHERE email = :email
        """), {
            "token_hash": sha256(old_token.encode()).digest(),
            "email": credentials["email"].lower(),
        })
    client.cookies.set(COOKIE, old_token, domain="kairos.test", path="/")

    response = client.post(LOGIN, json=credentials, headers={"Origin": ORIGIN})

    assert response.status_code == 200
    assert session_hashes(credentials["email"]) == {
        sha256(response.cookies[COOKIE].encode()).digest(),
    }


def test_login_rolls_back_revocation_when_insert_fails(
    client: TestClient, credentials: dict[str, str]
) -> None:
    """Preserve the previous session if PostgreSQL cannot save its replacement."""
    headers = {"Origin": ORIGIN}
    original = client.post(LOGIN, json=credentials, headers=headers)
    assert original.status_code == 200
    original_hash = sha256(original.cookies[COOKIE].encode()).digest()

    with patch("kairos.auth.service._INSERT_SESSION", text("SELECT 1 / 0")):
        response = client.post(LOGIN, json=credentials, headers=headers)

    assert response.status_code == 503
    assert response.json() == {"detail": "Database temporarily unavailable."}
    assert "set-cookie" not in response.headers
    assert session_hashes(credentials["email"]) == {original_hash}
