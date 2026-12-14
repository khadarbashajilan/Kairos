"""Shared fixtures for backend integration tests."""

import os
from collections.abc import Callable

import pytest
from dotenv import dotenv_values
from sqlalchemy import text

from app import app
from kairos.config import ENV_FILE, SMTPSettings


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
