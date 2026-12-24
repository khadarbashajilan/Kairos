"""Account registration API behavior."""

import logging
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4

import pytest
import psycopg
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from app import app
from kairos.auth.schemas import Account
from tests.utils.auth import ORIGIN, SIGNING_KEY


REGISTER = "/api/auth/register"


@pytest.fixture
def auth_env(database_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Registration emails a code, so it needs the origin and signing key."""
    monkeypatch.setenv("AUTH_ALLOWED_ORIGIN", ORIGIN)
    monkeypatch.setenv("AUTH_JWT_SIGNING_KEY", SIGNING_KEY)


@pytest.fixture
def client(auth_env: None) -> Iterator[TestClient]:
    """Start the app for HTTP requests and shut it down after the test."""
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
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
    auth_env: None, payload: dict[str, str]
) -> None:
    """Verify account validation failure returns 500 and leaves no user row."""
    with TestClient(app, raise_server_exceptions=False, headers={"Origin": ORIGIN}) as client:
        with patch.object(Account, "model_validate", side_effect=ValueError):
            response = client.post(REGISTER, json=payload)

        assert response.status_code == 500
        assert account_count(payload["email"].lower()) == 0


def test_hide_database_parameters_and_return_generic_error(
    client: TestClient, payload: dict[str, str], caplog: pytest.LogCaptureFixture
) -> None:
    """Verify a SQL error returns a generic 500 and keeps the password out of logs."""
    with pytest.raises(SQLAlchemyError) as raised:
        with app.state.engine.connect() as connection:
            connection.execute(text("SELECT 1 / :divisor, :secret"), {
                "divisor": 0,
                "secret": payload["password"],
            })
    assert payload["password"] not in str(raised.value)

    with (
        patch("kairos.api.routes.accounts.create_account", side_effect=raised.value),
        caplog.at_level(logging.ERROR, logger="kairos.errors"),
    ):
        response = client.post(REGISTER, json=payload)

    assert response.status_code == 500, response.text
    assert response.json() == {"detail": "Internal server error."}
    error_logs = [
        record.getMessage()
        for record in caplog.records
        if record.name == "kairos.errors" and record.levelno >= logging.ERROR
    ]
    assert error_logs
    assert payload["password"] not in "\n".join(error_logs)


@pytest.mark.parametrize(
    ("error", "expected_status", "detail"),
    [
        (PoolTimeoutError("private diagnostic"), 503, "Database temporarily unavailable."),
        (OperationalError(None, None, psycopg.OperationalError("private diagnostic")),
         503, "Database temporarily unavailable."),
        (IntegrityError(None, None, psycopg.errors.CheckViolation("private diagnostic")),
         500, "Internal server error."),
    ],
)
def test_database_failure_classification(
    client: TestClient, payload: dict[str, str], caplog: pytest.LogCaptureFixture,
    error: SQLAlchemyError, expected_status: int, detail: str,
) -> None:
    with patch("kairos.api.routes.accounts.create_account", side_effect=error):
        response = client.post(REGISTER, json=payload)

    assert response.status_code == expected_status
    assert response.json() == {"detail": detail}
    assert "POST register" in caplog.text
    assert "private diagnostic" not in caplog.text
