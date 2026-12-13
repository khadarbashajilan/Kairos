"""Integration tests for registration and database error handling."""

import logging
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError

from app import app
from kairos.auth.schemas import Account

REGISTER = "/api/auth/register"


@pytest.fixture
def client(database_env: None) -> Iterator[TestClient]:
    """Start the app for HTTP requests and shut it down after the test."""
    with TestClient(app) as client:
        yield client


@pytest.fixture
def payload() -> dict[str, str]:
    """Build a valid sign-up request with a unique uppercase email."""
    return {
        "email": f"registration-{uuid4().hex}@example.com".upper(),
        "password": "kairos1!",
    }


def account_count(email: str) -> int:
    """Count stored users with the given email to check whether an insert persisted."""
    with app.state.engine.connect() as connection:
        return connection.execute(
            text("SELECT count(*) FROM users WHERE email = :email"),
            {"email": email},
        ).scalar_one()


def test_register_and_reject_duplicate(
    client: TestClient, payload: dict[str, str], delete_test_account: Callable[[str], None]
) -> None:
    """Verify concurrent sign-ups create one account with defaults and a hashed password."""
    email = payload["email"].lower()
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            requests = [executor.submit(client.post, REGISTER, json=payload) for _ in range(2)]
            responses = [request.result(timeout=5) for request in requests]

        created, duplicate = sorted(responses, key=lambda response: response.status_code)
        assert created.status_code == 201, created.text
        assert duplicate.status_code == 409, duplicate.text

        account = created.json()
        assert set(account) == {"id", "email", "time_zone"}
        assert account["email"] == email
        assert account["time_zone"] == "Asia/Kolkata"

        with app.state.engine.connect() as connection:
            password_hash = connection.execute(
                text("SELECT password_hash FROM users WHERE email = :email"),
                {"email": email},
            ).scalar_one()
        assert password_hash.startswith("$argon2id$")
    finally:
        delete_test_account(email)


def test_startup_refuses_a_database_without_migrations(database_env: None) -> None:
    """Verify startup fails when the database reports no applied migration."""
    with (
        patch("kairos.db.MigrationContext.get_current_heads", return_value=()),
        pytest.raises(RuntimeError, match="Database schema is out of date"),
        TestClient(app),
    ):
        pass


def test_database_statement_timeout_and_connection_recovery(
    database_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify PostgreSQL cancels a slow query and the next query succeeds."""
    monkeypatch.setenv("DATABASE_STATEMENT_TIMEOUT_MS", "100")

    with TestClient(app):
        engine = app.state.engine
        with pytest.raises(DBAPIError) as raised, engine.connect() as connection:
            connection.execute(text("SELECT pg_sleep(1)"))
        assert raised.value.orig.sqlstate == "57014"

        with engine.connect() as connection:
            timeout = connection.execute(text("SHOW statement_timeout")).scalar_one()
            assert timeout == "100ms"
            assert connection.execute(text("SELECT 1")).scalar_one() == 1


def test_validate_email_after_lowercasing(client: TestClient, payload: dict[str, str]) -> None:
    """Verify an email that becomes invalid after lowercasing is rejected before insertion."""
    domain = ".".join(["a" * 60, "b" * 60, uuid4().hex + "c" * 8, "com"])
    email = f"{'İ' * 40}@{domain}"

    response = client.post(REGISTER, json={**payload, "email": email})

    assert response.status_code == 422, response.text
    assert response.json()["detail"][0]["loc"] == ["body", "email"]
    assert account_count(email.lower()) == 0


def test_validate_portable_time_zone_and_redact_password(
    client: TestClient, payload: dict[str, str]
) -> None:
    """Verify the response identifies both invalid fields while omitting the submitted password."""
    response = client.post(REGISTER, json={
        **payload,
        "password": "test!",
        "time_zone": "posixrules",
    })

    assert response.status_code == 422, response.text
    assert "test!" not in response.text
    invalid_fields = {issue["loc"][-1] for issue in response.json()["detail"]}
    assert invalid_fields == {"password", "time_zone"}


@pytest.mark.parametrize(
    ("password", "error"),
    [
        ("kairo1!", "too_short"),
        ("a" * 127 + "1!", "too_long"),
        ("only-letters-and-punctuation!", "value_error"),
        ("onlylettersanddigits1", "value_error"),
        ("only letters and digits1", "value_error"),
    ],
)
def test_register_rejects_password_outside_policy(
    client: TestClient,
    payload: dict[str, str],
    delete_test_account: Callable[[str], None],
    password: str,
    error: str,
) -> None:
    """Reject invalid passwords without echoing them or creating an account."""
    email = payload["email"].lower()
    response = client.post(REGISTER, json={**payload, "password": password})

    try:
        assert response.status_code == 422, response.text
        [issue] = response.json()["detail"]
        assert issue["loc"] == ["body", "password"]
        assert issue["type"] == error
        assert password not in response.text
        assert account_count(email) == 0
    finally:
        if response.status_code == 201:
            delete_test_account(email)


def test_roll_back_if_account_response_validation_fails(
    database_env: None, payload: dict[str, str]
) -> None:
    """Verify account validation failure returns 500 and leaves no user row."""
    with TestClient(app, raise_server_exceptions=False) as client:
        with patch.object(Account, "model_validate", side_effect=ValueError):
            response = client.post(REGISTER, json=payload)

        assert response.status_code == 500
        assert account_count(payload["email"].lower()) == 0


def test_hide_database_parameters_and_return_generic_error(
    client: TestClient, payload: dict[str, str], caplog: pytest.LogCaptureFixture
) -> None:
    """Verify a SQL error returns a generic 503 and keeps the password out of logs."""
    with pytest.raises(SQLAlchemyError) as raised:
        with app.state.engine.connect() as connection:
            connection.execute(text("SELECT 1 / :divisor, :secret"), {
                "divisor": 0,
                "secret": payload["password"],
            })
    assert payload["password"] not in str(raised.value)

    with (
        patch("kairos.auth.routes.create_account", side_effect=raised.value),
        caplog.at_level(logging.ERROR, logger="kairos.errors"),
    ):
        response = client.post(REGISTER, json=payload)

    assert response.status_code == 503, response.text
    assert response.json() == {"detail": "Database temporarily unavailable."}
    error_logs = [
        record.getMessage()
        for record in caplog.records
        if record.name == "kairos.errors" and record.levelno >= logging.ERROR
    ]
    assert error_logs
    assert payload["password"] not in "\n".join(error_logs)
