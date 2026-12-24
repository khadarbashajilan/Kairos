"""Shared fixtures for backend integration tests."""

import os
from collections.abc import Callable, Iterator
from unittest.mock import patch
from uuid import uuid4

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import app
from kairos.auth import rate_limit
from kairos.config import ENV_FILE, SMTPSettings
from tests.utils.auth import ORIGIN, SIGNING_KEY, TTL_SECONDS, mark_verified


@pytest.fixture(autouse=True)
def sent_codes() -> Iterator[dict[str, str]]:
    """Capture verification codes by recipient so no test contacts a mail server."""
    codes: dict[str, str] = {}
    with patch(
        "kairos.auth.verification.send_code_email",
        side_effect=lambda _settings, recipient, code: codes.__setitem__(recipient, code),
    ):
        yield codes


@pytest.fixture(autouse=True)
def fresh_rate_limits() -> None:
    """Start each test with no counted attempts, so one test cannot limit another."""
    rate_limit.reset()


@pytest.fixture
def smtp_settings() -> SMTPSettings:
    return SMTPSettings(
        host="smtp.kairos.test",
        sender="accounts@example.com",
        username="test-user",
        password="test-smtp-password",
    )


@pytest.fixture
def smtp_env(monkeypatch: pytest.MonkeyPatch, smtp_settings: SMTPSettings) -> None:
    monkeypatch.setenv("SMTP__HOST", smtp_settings.host)
    monkeypatch.setenv("SMTP__PORT", str(smtp_settings.port))
    monkeypatch.setenv("SMTP__SENDER", smtp_settings.sender)
    monkeypatch.setenv("SMTP__USERNAME", smtp_settings.username)
    monkeypatch.setenv("SMTP__PASSWORD", smtp_settings.password.get_secret_value())


@pytest.fixture
def database_env(monkeypatch: pytest.MonkeyPatch, smtp_env: None) -> None:
    """Point the app at the test database for the duration of the test."""
    database_url = os.environ.get("KAIROS_TEST_DATABASE_URL")
    if not database_url:
        database_url = dotenv_values(ENV_FILE).get("KAIROS_TEST_DATABASE_URL")

    if not database_url:
        pytest.fail("Set KAIROS_TEST_DATABASE_URL or add it to server/.env.", pytrace=False)

    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("DATABASE_STATEMENT_TIMEOUT_MS", "10000")


@pytest.fixture
def delete_test_account() -> Callable[[str], None]:
    """Provide account cleanup to tests that have started the app."""

    def delete_account(email: str) -> None:
        """Remove the test user and its sessions through the foreign key cascade."""
        with app.state.engine.begin() as connection:
            connection.execute(
                text("DELETE FROM users WHERE email = :email"), {"email": email.lower()}
            )

    return delete_account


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
        response = client.post("/api/auth/register", json=payload, headers={"Origin": ORIGIN})
        assert response.status_code == 201, response.text
        mark_verified(payload["email"])
        yield payload
    finally:
        delete_test_account(payload["email"])


@pytest.fixture
def reset_credentials(
    client: TestClient, delete_test_account: Callable[[str], None]
) -> Iterator[dict[str, str]]:
    payload = {"email": f"reset-{uuid4().hex}@example.com", "password": "old-test-password1!"}
    response = client.post("/api/auth/register", json=payload, headers={"Origin": ORIGIN})
    assert response.status_code == 201, response.text
    mark_verified(payload["email"])
    try:
        yield payload
    finally:
        delete_test_account(payload["email"])
