"""Exercise the workspace session dependency through Notes routes."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import app
from tests.utils.auth import COOKIE, LOGIN, ORIGIN, SIGNING_KEY


def test_current_account_and_logout(client: TestClient, credentials: dict[str, str]) -> None:
    assert client.get("/api/notes").status_code == 401
    origin = {"Origin": ORIGIN}
    login = client.post(LOGIN, json=credentials, headers=origin)
    assert login.status_code == 200
    assert client.get("/api/notes").status_code == 200
    note = {"title": "Private", "text": ""}
    assert client.post("/api/notes", json=note).status_code == 403
    untrusted = {"Origin": "https://other.test"}
    assert client.post("/api/notes", json=note, headers=untrusted).status_code == 403
    assert client.get("/api/notes").json() == []

    token = login.cookies[COOKIE]
    assert client.post("/api/auth/logout", headers=origin).status_code == 204
    client.cookies.set(COOKIE, token)
    assert client.get("/api/notes").status_code == 401


@pytest.mark.parametrize("expired", ["cookie", "database"])
def test_each_session_expiry_is_enforced(
    client: TestClient, credentials: dict[str, str], expired: str
) -> None:
    login = client.post(LOGIN, json=credentials, headers={"Origin": ORIGIN})
    assert login.status_code == 200
    token = login.cookies[COOKIE]
    account_id = login.json()["id"]
    with app.state.engine.begin() as connection:
        if expired == "database":
            connection.execute(text("UPDATE auth_sessions SET expires_at = now() WHERE user_id = :id"),
                               {"id": account_id})
        else:
            key = bytes.fromhex(SIGNING_KEY)
            claims = jwt.decode(token, key, algorithms=["HS256"], audience="kairos-web")
            claims["iat"] = datetime.now(UTC) - timedelta(hours=2)
            claims["exp"] = datetime.now(UTC) - timedelta(hours=1)
            token = jwt.encode(claims, key, algorithm="HS256")
            connection.execute(text("UPDATE auth_sessions SET token_hash = :digest WHERE user_id = :id"),
                               {"id": account_id, "digest": sha256(token.encode()).digest()})

    client.cookies.clear()
    client.cookies.set(COOKIE, token)
    assert client.get("/api/notes").status_code == 401


def test_invalid_cookie(client: TestClient) -> None:
    client.cookies.clear()
    client.cookies.set(COOKIE, "invalid-session")
    assert client.get("/api/notes").status_code == 401
