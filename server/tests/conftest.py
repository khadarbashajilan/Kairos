"""Shared fixtures for backend integration tests."""

import os
from collections.abc import Callable

import pytest
from dotenv import dotenv_values
from sqlalchemy import text

from app import app
from kairos.config import ENV_FILE


@pytest.fixture
def database_env(monkeypatch: pytest.MonkeyPatch) -> None:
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
