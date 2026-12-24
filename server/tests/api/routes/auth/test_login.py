"""Login, session cookies, and session rotation."""

from datetime import UTC, datetime
from hashlib import sha256
from http.cookies import SimpleCookie
from secrets import token_urlsafe
from unittest.mock import patch
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from sqlalchemy import text

from app import app
from tests.utils.auth import COOKIE, LOGIN, ORIGIN, SIGNING_KEY, TTL_SECONDS, session_hashes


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

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error."}
    assert "set-cookie" not in response.headers
    assert session_hashes(credentials["email"]) == {original_hash}


def test_login_removes_only_the_accounts_expired_sessions(
    client: TestClient, credentials: dict[str, str], reset_credentials: dict[str, str]
) -> None:
    """Delete this account's expired sessions, keeping active ones and other accounts' rows."""
    expired, active, other = (token_urlsafe(32).encode() for _ in range(3))
    with app.state.engine.begin() as connection:
        for token, account, lifetime in (
            (expired, credentials, "-1 minute"),
            (active, credentials, "1 hour"),
            (other, reset_credentials, "-1 minute"),
        ):
            connection.execute(text("""
                INSERT INTO auth_sessions (token_hash, user_id, expires_at)
                SELECT :token_hash, id, now() + CAST(:lifetime AS interval)
                FROM users WHERE email = :email
            """), {
                "token_hash": sha256(token).digest(),
                "email": account["email"].lower(),
                "lifetime": lifetime,
            })

    response = client.post(LOGIN, json=credentials, headers={"Origin": ORIGIN})

    assert response.status_code == 200
    assert session_hashes(credentials["email"]) == {
        sha256(active).digest(),
        sha256(response.cookies[COOKIE].encode()).digest(),
    }
    assert session_hashes(reset_credentials["email"]) == {sha256(other).digest()}
