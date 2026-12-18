"""Password reset API behavior."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import app
from kairos.auth import service
from tests.utils.password_reset import FORGOT, RESET, HEADERS, NEW_PASSWORD, deliver, request_and_deliver_token


def test_requests_have_same_response_and_queue_one_email(
    client: TestClient, reset_credentials: dict[str, str]
) -> None:
    email = reset_credentials["email"]
    with ThreadPoolExecutor(max_workers=2) as executor:
        requests = [
            executor.submit(client.post, FORGOT, json={"email": email.upper()}, headers=HEADERS)
            for _ in range(2)
        ]
        responses = [request.result(timeout=5) for request in requests]
    responses.append(
        client.post(FORGOT, json={"email": f"{uuid4().hex}@example.com"}, headers=HEADERS)
    )

    for response in responses:
        assert response.status_code == 202, response.text
        assert response.content == b""
        assert response.headers["cache-control"] == "no-store"

    with patch("kairos.auth.password_reset_mail.send_reset_email") as send:
        assert deliver()
        send.assert_called_once()
        assert send.call_args.args[1] == email
        assert client.post(FORGOT, json={"email": email}, headers=HEADERS).status_code == 202
        assert deliver()
        send.assert_called_once()


def test_reset_is_single_use_and_revokes_sessions(
    client: TestClient, reset_credentials: dict[str, str]
) -> None:
    old_login = client.post("/api/auth/login", json=reset_credentials, headers=HEADERS)
    assert old_login.status_code == 200, old_login.text
    token = request_and_deliver_token(client, reset_credentials["email"])
    payload = {"token": token, "password": NEW_PASSWORD}

    with ThreadPoolExecutor(max_workers=2) as executor:
        requests = [executor.submit(client.post, RESET, json=payload, headers=HEADERS) for _ in range(2)]
        results = [request.result(timeout=5) for request in requests]
    updated, invalid = sorted(results, key=lambda response: response.status_code)
    assert updated.status_code == 204, updated.text
    assert updated.content == b""
    assert "set-cookie" not in updated.headers
    assert invalid.status_code == 400, invalid.text

    with app.state.engine.connect() as connection:
        assert connection.execute(text("""
            SELECT count(*) FROM auth_sessions JOIN users ON users.id = auth_sessions.user_id
            WHERE users.email = :email
        """), {"email": reset_credentials["email"]}).scalar_one() == 0
    assert client.post("/api/auth/login", json=reset_credentials, headers=HEADERS).status_code == 401
    new_login = client.post(
        "/api/auth/login", json={**reset_credentials, "password": NEW_PASSWORD}, headers=HEADERS
    )
    assert new_login.status_code == 200, new_login.text


def test_reset_blocks_in_flight_login_with_old_password(
    client: TestClient, reset_credentials: dict[str, str]
) -> None:
    token = request_and_deliver_token(client, reset_credentials["email"])
    verified = Event()
    resume = Event()
    authenticate = service._authenticate_account

    def pause_after_verification(engine, login):
        account = authenticate(engine, login)
        assert account is not None
        verified.set()
        assert resume.wait(timeout=5)
        return account

    with (
        patch.object(service, "_authenticate_account", side_effect=pause_after_verification),
        ThreadPoolExecutor(max_workers=1) as executor,
    ):
        login = executor.submit(client.post, "/api/auth/login", json=reset_credentials, headers=HEADERS)
        try:
            assert verified.wait(timeout=5)
            response = client.post(RESET, json={"token": token, "password": NEW_PASSWORD}, headers=HEADERS)
            assert response.status_code == 204, response.text
        finally:
            resume.set()
        response = login.result(timeout=5)
    assert response.status_code == 401
    assert "set-cookie" not in response.headers


def test_failed_session_revocation_rolls_back_token_and_password(
    client: TestClient, reset_credentials: dict[str, str]
) -> None:
    token = request_and_deliver_token(client, reset_credentials["email"])
    payload = {"token": token, "password": NEW_PASSWORD}
    with patch("kairos.auth.password_reset._REVOKE_SESSIONS", text("SELECT 1 / 0")):
        response = client.post(RESET, json=payload, headers=HEADERS)
    assert response.status_code == 503
    assert client.post("/api/auth/login", json=reset_credentials, headers=HEADERS).status_code == 200
    assert client.post(RESET, json=payload, headers=HEADERS).status_code == 204


def test_forged_and_expired_tokens_leave_password_unchanged(
    client: TestClient, reset_credentials: dict[str, str]
) -> None:
    token = request_and_deliver_token(client, reset_credentials["email"])
    forged = token[:-1] + ("0" if token[-1] != "0" else "1")
    response = client.post(RESET, json={"token": forged, "password": NEW_PASSWORD}, headers=HEADERS)
    assert response.status_code == 400

    with app.state.engine.begin() as connection:
        connection.execute(text("""
            UPDATE password_resets SET expires_at = now() - interval '1 second'
            FROM users WHERE users.id = password_resets.user_id AND users.email = :email
        """), {"email": reset_credentials["email"]})
    response = client.post(RESET, json={"token": token, "password": NEW_PASSWORD}, headers=HEADERS)
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid or expired reset token."}
    assert client.post("/api/auth/login", json=reset_credentials, headers=HEADERS).status_code == 200
    assert request_and_deliver_token(client, reset_credentials["email"]) != token


def test_origin_and_validation_failures_do_not_consume_token(
    client: TestClient, reset_credentials: dict[str, str]
) -> None:
    email = reset_credentials["email"]
    assert client.post(FORGOT, json={"email": email}).status_code == 403
    assert client.post(FORGOT, json={"email": "invalid"}, headers=HEADERS).status_code == 422
    with patch("kairos.auth.password_reset_mail.send_reset_email") as send:
        assert deliver()
        send.assert_not_called()

    token = request_and_deliver_token(client, email)
    valid = {"token": token, "password": NEW_PASSWORD}
    assert client.post(RESET, json=valid, headers={"Origin": "https://other.test"}).status_code == 403
    invalid = {"token": "private-token", "password": "short!"}
    response = client.post(RESET, json=invalid, headers=HEADERS)
    assert response.status_code == 422
    assert {issue["loc"][-1] for issue in response.json()["detail"]} == {"token", "password"}
    assert all(value not in response.text for value in invalid.values())

    response = client.post(RESET, json={**valid, "password": "letters-only"}, headers=HEADERS)
    assert response.status_code == 422
    assert client.post(RESET, json=valid, headers=HEADERS).status_code == 204


def test_reset_unavailable_without_auth_origin(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(app.state.settings, "auth_allowed_origin", None)
    assert client.post(FORGOT, json={"email": "user@example.com"}, headers=HEADERS).status_code == 503
    assert client.post(RESET, json={"token": "0" * 96, "password": NEW_PASSWORD}, headers=HEADERS).status_code == 503
