"""Email verification with a one-time code."""

from collections.abc import Callable, Iterator
from smtplib import SMTPServerDisconnected
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import app
from tests.utils.auth import LOGIN, ORIGIN, session_hashes
from .password_reset import HEADERS, NEW_PASSWORD, RESET, request_token

REGISTER = "/api/auth/register"
VERIFY = "/api/auth/verify-email"
RESEND = "/api/auth/resend-code"


@pytest.fixture
def account(client: TestClient, delete_test_account: Callable[[str], None]) -> Iterator[dict[str, str]]:
    """Register an account that is still unverified."""
    payload = {"email": f"verify-{uuid4().hex}@example.com", "password": "verify-password1!"}
    response = client.post(REGISTER, json=payload, headers=HEADERS)
    assert response.status_code == 201, response.text
    yield payload
    delete_test_account(payload["email"])


def wrong(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


def age(email: str, assignment: str) -> None:
    """Move a stored code's times or counters for limit tests."""
    with app.state.engine.begin() as connection:
        connection.execute(text(f"""
            UPDATE email_verifications AS v SET {assignment}
            FROM users WHERE users.id = v.user_id AND users.email = :email
        """), {"email": email})


def test_login_works_only_after_the_right_code(
    client: TestClient, account: dict[str, str], sent_codes: dict[str, str]
) -> None:
    code = sent_codes[account["email"]]
    assert len(code) == 6 and code.isdigit()
    response = client.post(LOGIN, json=account, headers=HEADERS)
    assert response.status_code == 403
    assert response.json() == {"detail": "Verify your email to sign in."}
    assert session_hashes(account["email"]) == set()

    assert client.post(VERIFY, json={**account, "code": wrong(code)}, headers=HEADERS).status_code == 400
    assert client.post(VERIFY, json={**account, "code": code}, headers=HEADERS).status_code == 204
    assert client.post(LOGIN, json=account, headers=HEADERS).status_code == 200


def test_code_stops_working_after_five_wrong_tries(
    client: TestClient, account: dict[str, str], sent_codes: dict[str, str]
) -> None:
    code = sent_codes[account["email"]]
    for _ in range(5):
        assert client.post(VERIFY, json={**account, "code": wrong(code)}, headers=HEADERS).status_code == 400
    assert client.post(VERIFY, json={**account, "code": code}, headers=HEADERS).status_code == 400


def test_expired_code_is_rejected(
    client: TestClient, account: dict[str, str], sent_codes: dict[str, str]
) -> None:
    age(account["email"], "expires_at = now()")
    body = {**account, "code": sent_codes[account["email"]]}
    assert client.post(VERIFY, json=body, headers=HEADERS).status_code == 400


def test_resend_is_limited_and_replaces_the_code(
    client: TestClient, account: dict[str, str], sent_codes: dict[str, str]
) -> None:
    email = account["email"]
    assert client.post(RESEND, json=account, headers=HEADERS).status_code == 429
    age(email, "sent_at = now() - interval '1 minute'")
    with patch("kairos.auth.verification.randbelow", return_value=(int(sent_codes[email]) + 1) % 1_000_000):
        old = sent_codes[email]
        assert client.post(RESEND, json=account, headers=HEADERS).status_code == 202
    assert client.post(VERIFY, json={**account, "code": old}, headers=HEADERS).status_code == 400
    assert client.post(VERIFY, json={**account, "code": sent_codes[email]}, headers=HEADERS).status_code == 204


def test_resend_stops_at_five_codes_a_day(client: TestClient, account: dict[str, str]) -> None:
    for expected in (202, 202, 202, 202, 429):
        age(account["email"], "sent_at = now() - interval '1 minute'")
        assert client.post(RESEND, json=account, headers=HEADERS).status_code == expected
    age(account["email"], "window_started_at = now() - interval '24 hours'")
    assert client.post(RESEND, json=account, headers=HEADERS).status_code == 202


@pytest.mark.parametrize("path", [VERIFY, RESEND])
def test_requires_the_password_and_trusted_origin(
    client: TestClient, account: dict[str, str], sent_codes: dict[str, str], path: str
) -> None:
    body = {**account, "code": sent_codes[account["email"]]}
    assert client.post(path, json={**body, "password": "wrong"}, headers=HEADERS).status_code == 401
    assert client.post(path, json=body).status_code == 403
    assert client.post(path, json=body, headers={"Origin": "https://other.test"}).status_code == 403
    assert client.post(LOGIN, json=account, headers=HEADERS).status_code == 403


def test_register_requires_trusted_origin(client: TestClient) -> None:
    payload = {"email": f"origin-{uuid4().hex}@example.com", "password": "verify-password1!"}
    assert client.post(REGISTER, json=payload).status_code == 403


def test_failed_delivery_allows_an_immediate_retry(
    client: TestClient, delete_test_account: Callable[[str], None], sent_codes: dict[str, str]
) -> None:
    payload = {"email": f"smtp-{uuid4().hex}@example.com", "password": "verify-password1!"}
    try:
        with patch("kairos.auth.verification.send_code_email", side_effect=SMTPServerDisconnected("private")):
            assert client.post(REGISTER, json=payload, headers={"Origin": ORIGIN}).status_code == 201
        assert client.post(RESEND, json=payload, headers=HEADERS).status_code == 202
        assert payload["email"] in sent_codes
    finally:
        delete_test_account(payload["email"])


def test_password_reset_also_verifies(client: TestClient, account: dict[str, str]) -> None:
    token = request_token(client, account["email"])
    assert client.post(RESET, json={"token": token, "password": NEW_PASSWORD}, headers=HEADERS).status_code == 204
    assert client.post(LOGIN, json={**account, "password": NEW_PASSWORD}, headers=HEADERS).status_code == 200


def test_a_session_does_not_work_for_an_unverified_account(
    client: TestClient, account: dict[str, str], sent_codes: dict[str, str]
) -> None:
    """Protected routes check verification themselves, not only login."""
    code = sent_codes[account["email"]]
    assert client.post(VERIFY, json={**account, "code": code}, headers=HEADERS).status_code == 204
    assert client.post(LOGIN, json=account, headers=HEADERS).status_code == 200
    assert client.get("/api/notes").status_code == 200

    with app.state.engine.begin() as connection:
        connection.execute(
            text("UPDATE users SET email_verified_at = NULL WHERE email = :email"),
            {"email": account["email"]},
        )

    for path in ("/api/auth/me", "/api/notes", "/api/today"):
        assert client.get(path).status_code == 401, path
