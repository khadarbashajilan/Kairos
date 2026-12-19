"""Exercise the workspace dependency before exposing Notes routes."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Annotated
from uuid import UUID

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import app
from kairos.api.dependencies import require_account_id
from tests.utils.auth import COOKIE, LOGIN, ORIGIN, SIGNING_KEY


@pytest.fixture
def protected(client: TestClient) -> Iterator[TestClient]:
    probe = FastAPI()
    probe.state.engine = app.state.engine
    probe.state.settings = app.state.settings

    @probe.api_route("/", methods=["GET", "POST"])
    def account(account_id: Annotated[UUID, Depends(require_account_id)]) -> UUID:
        return account_id

    with TestClient(probe, base_url=ORIGIN) as browser:
        yield browser


def test_current_account_and_logout(
    client: TestClient, credentials: dict[str, str], protected: TestClient
) -> None:
    assert protected.get("/").status_code == 401
    origin = {"Origin": ORIGIN}
    login = client.post(LOGIN, json=credentials, headers=origin)
    assert login.status_code == 200
    protected.cookies.update(login.cookies)
    read = protected.get("/")
    assert read.status_code == 200
    assert read.json() == login.json()["id"]
    assert protected.post("/", headers=origin).json() == read.json()
    assert protected.post("/").status_code == 403
    assert protected.post("/", headers={"Origin": "https://other.test"}).status_code == 403

    assert client.post("/api/auth/logout", headers=origin).status_code == 204
    assert protected.get("/").status_code == 401


@pytest.mark.parametrize("expired", ["cookie", "database"])
def test_each_session_expiry_is_enforced(
    client: TestClient, credentials: dict[str, str], protected: TestClient, expired: str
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

    protected.cookies.set(COOKIE, token)
    assert protected.get("/").status_code == 401


def test_invalid_cookie(protected: TestClient) -> None:
    protected.cookies.set(COOKIE, "invalid-session")
    assert protected.get("/").status_code == 401
