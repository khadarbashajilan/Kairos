"""Integration tests for session revocation and cookie expiry on logout."""

from hashlib import sha256
from http.cookies import SimpleCookie
from secrets import token_urlsafe
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text

from app import app
from kairos.config import Settings
from test_login import COOKIE, LOGIN, ORIGIN, client, credentials, session_hashes


LOGOUT = "/api/auth/logout"
TRUSTED_ORIGIN = {"Origin": ORIGIN}


def sign_in(client: TestClient, credentials: dict[str, str]) -> str:
    response = client.post(LOGIN, json=credentials, headers=TRUSTED_ORIGIN)
    assert response.status_code == 200
    return response.cookies[COOKIE]


def assert_logged_out(response: Response) -> None:
    assert response.status_code == 204
    assert response.content == b""
    assert response.headers["Cache-Control"] == "no-store"

    cookie = SimpleCookie(response.headers["Set-Cookie"])[COOKIE]
    assert cookie.value == ""
    assert cookie["max-age"] == "0"
    assert cookie["secure"] and cookie["httponly"]
    assert cookie["path"] == "/" and not cookie["domain"]
    assert cookie["samesite"].lower() == "lax"


def test_logout_revokes_current_session_and_can_be_repeated(
    client: TestClient, credentials: dict[str, str]
) -> None:
    other_device_token = sign_in(client, credentials)
    client.cookies.clear()
    current_token = sign_in(client, credentials)
    other_digest = sha256(other_device_token.encode()).digest()
    assert session_hashes(credentials["email"]) == {
        sha256(current_token.encode()).digest(),
        other_digest,
    }

    assert_logged_out(client.post(LOGOUT, headers=TRUSTED_ORIGIN))
    assert client.cookies.get(COOKIE) is None
    assert session_hashes(credentials["email"]) == {other_digest}

    # Replay the revoked cookie to exercise an idempotent retry.
    client.cookies.set(COOKIE, current_token, domain="kairos.test", path="/")
    assert_logged_out(client.post(LOGOUT, headers=TRUSTED_ORIGIN))
    assert session_hashes(credentials["email"]) == {other_digest}

    # The same credentials can create a new session after logout.
    new_token = sign_in(client, credentials)
    assert new_token != current_token
    assert session_hashes(credentials["email"]) == {
        sha256(new_token.encode()).digest(),
        other_digest,
    }


def test_logout_without_cookie_skips_revocation(client: TestClient) -> None:
    with patch("kairos.auth.service._REVOKE_SESSION", text("SELECT 1 / 0")):
        response = client.post(LOGOUT, headers=TRUSTED_ORIGIN)

    assert_logged_out(response)


def test_logout_with_unknown_cookie_preserves_existing_session(
    client: TestClient, credentials: dict[str, str]
) -> None:
    active_token = sign_in(client, credentials)
    client.cookies.set(COOKIE, token_urlsafe(32), domain="kairos.test", path="/")

    assert_logged_out(client.post(LOGOUT, headers=TRUSTED_ORIGIN))
    assert session_hashes(credentials["email"]) == {sha256(active_token.encode()).digest()}


@pytest.mark.parametrize("expired", [False, True], ids=["active", "expired"])
def test_logout_revokes_a_stored_legacy_token(
    client: TestClient, credentials: dict[str, str], expired: bool
) -> None:
    legacy_token = token_urlsafe(32)
    legacy_digest = sha256(legacy_token.encode()).digest()
    with app.state.engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO auth_sessions (token_hash, user_id, expires_at)
                SELECT :token_hash, id, now() + make_interval(secs => :offset_seconds)
                FROM users WHERE email = :email
            """),
            {
                "token_hash": legacy_digest,
                "offset_seconds": -60 if expired else 3600,
                "email": credentials["email"].lower(),
            },
        )
    client.cookies.set(COOKIE, legacy_token, domain="kairos.test", path="/")
    assert session_hashes(credentials["email"]) == {legacy_digest}

    assert_logged_out(client.post(LOGOUT, headers=TRUSTED_ORIGIN))
    assert session_hashes(credentials["email"]) == set()


@pytest.mark.parametrize("origin", [None, "null", "https://untrusted.test"])
def test_logout_rejects_untrusted_origin(
    client: TestClient, credentials: dict[str, str], origin: str | None
) -> None:
    token = sign_in(client, credentials)
    headers = {} if origin is None else {"Origin": origin}

    response = client.post(LOGOUT, headers=headers)

    assert response.status_code == 403
    assert response.json() == {"detail": "Untrusted request origin."}
    assert "Set-Cookie" not in response.headers
    assert session_hashes(credentials["email"]) == {sha256(token.encode()).digest()}


def test_logout_rejects_requests_when_auth_is_disabled(database_env: None) -> None:
    settings = Settings(auth_allowed_origin=None, auth_jwt_signing_key=None)
    with patch("app.Settings", return_value=settings), TestClient(app, base_url=ORIGIN) as client:
        response = client.post(LOGOUT, headers=TRUSTED_ORIGIN)

    assert response.status_code == 403
    assert "Set-Cookie" not in response.headers


def test_logout_can_be_retried_after_revocation_fails(
    client: TestClient, credentials: dict[str, str]
) -> None:
    token = sign_in(client, credentials)
    with patch("kairos.auth.service._REVOKE_SESSION", text("SELECT 1 / 0")):
        response = client.post(LOGOUT, headers=TRUSTED_ORIGIN)

    assert response.status_code == 503
    assert response.json() == {"detail": "Database temporarily unavailable."}
    assert "Set-Cookie" not in response.headers
    assert client.cookies.get(COOKIE) == token
    assert session_hashes(credentials["email"]) == {sha256(token.encode()).digest()}

    assert_logged_out(client.post(LOGOUT, headers=TRUSTED_ORIGIN))
    assert session_hashes(credentials["email"]) == set()
