"""Integration tests for the password reset API and its delivery queue."""

from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from email import policy
from email.parser import BytesParser
from secrets import token_hex
from smtplib import SMTPServerDisconnected
from threading import Event
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text

from app import app
from kairos.auth import service
from kairos.auth.password_reset_mail import deliver_pending_resets, send_reset_email
from kairos.config import SMTPSettings, Settings


FORGOT = "/api/auth/forgot-password"
RESET = "/api/auth/reset-password"
ORIGIN = "https://kairos.test"
HEADERS = {"Origin": ORIGIN}
NEW_PASSWORD = "new-test-password1!"
SIGNING_KEY = token_hex(32)


@pytest.fixture
def client(database_env: None, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("AUTH_ALLOWED_ORIGIN", ORIGIN)
    monkeypatch.setenv("AUTH_JWT_SIGNING_KEY", SIGNING_KEY)
    with TestClient(app, base_url=ORIGIN) as client:
        yield client


@pytest.fixture
def credentials(
    client: TestClient, delete_test_account: Callable[[str], None]
) -> Iterator[dict[str, str]]:
    payload = {"email": f"reset-{uuid4().hex}@example.com", "password": "old-test-password1!"}
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201, response.text
    try:
        yield payload
    finally:
        delete_test_account(payload["email"])


def deliver() -> bool:
    delivery = app.state.settings.get_password_reset_delivery()
    assert delivery is not None
    return deliver_pending_resets(app.state.engine, delivery)


def token_from_link(reset_url: str) -> str:
    link = urlsplit(reset_url)
    assert link._replace(fragment="").geturl() == f"{ORIGIN}/reset-password"
    return parse_qs(link.fragment)["token"][0]


def request_and_deliver_token(client: TestClient, email: str) -> str:
    response = client.post(FORGOT, json={"email": email.upper()}, headers=HEADERS)
    assert response.status_code == 202, response.text
    with patch("kairos.auth.password_reset_mail.send_reset_email") as send:
        assert deliver()
    send.assert_called_once()
    _, recipient, reset_url = send.call_args.args
    assert recipient == email
    return token_from_link(reset_url)


def test_requests_have_same_response_and_queue_one_email(
    client: TestClient, credentials: dict[str, str]
) -> None:
    email = credentials["email"]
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
    client: TestClient, credentials: dict[str, str]
) -> None:
    old_login = client.post("/api/auth/login", json=credentials, headers=HEADERS)
    assert old_login.status_code == 200, old_login.text
    token = request_and_deliver_token(client, credentials["email"])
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
        """), {"email": credentials["email"]}).scalar_one() == 0
    assert client.post("/api/auth/login", json=credentials, headers=HEADERS).status_code == 401
    new_login = client.post(
        "/api/auth/login", json={**credentials, "password": NEW_PASSWORD}, headers=HEADERS
    )
    assert new_login.status_code == 200, new_login.text


def test_reset_blocks_in_flight_login_with_old_password(
    client: TestClient, credentials: dict[str, str]
) -> None:
    token = request_and_deliver_token(client, credentials["email"])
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
        login = executor.submit(client.post, "/api/auth/login", json=credentials, headers=HEADERS)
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
    client: TestClient, credentials: dict[str, str]
) -> None:
    token = request_and_deliver_token(client, credentials["email"])
    payload = {"token": token, "password": NEW_PASSWORD}
    with patch("kairos.auth.password_reset._REVOKE_SESSIONS", text("SELECT 1 / 0")):
        response = client.post(RESET, json=payload, headers=HEADERS)
    assert response.status_code == 503
    assert client.post("/api/auth/login", json=credentials, headers=HEADERS).status_code == 200
    assert client.post(RESET, json=payload, headers=HEADERS).status_code == 204


def test_forged_and_expired_tokens_leave_password_unchanged(
    client: TestClient, credentials: dict[str, str]
) -> None:
    token = request_and_deliver_token(client, credentials["email"])
    forged = token[:-1] + ("0" if token[-1] != "0" else "1")
    response = client.post(RESET, json={"token": forged, "password": NEW_PASSWORD}, headers=HEADERS)
    assert response.status_code == 400

    with app.state.engine.begin() as connection:
        connection.execute(text("""
            UPDATE password_resets SET expires_at = now() - interval '1 second'
            FROM users WHERE users.id = password_resets.user_id AND users.email = :email
        """), {"email": credentials["email"]})
    response = client.post(RESET, json={"token": token, "password": NEW_PASSWORD}, headers=HEADERS)
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid or expired reset token."}
    assert client.post("/api/auth/login", json=credentials, headers=HEADERS).status_code == 200
    assert request_and_deliver_token(client, credentials["email"]) != token


def test_origin_and_validation_failures_do_not_consume_token(
    client: TestClient, credentials: dict[str, str]
) -> None:
    email = credentials["email"]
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


def test_failed_smtp_delivery_requires_a_new_request_and_keeps_error_private(
    client: TestClient, credentials: dict[str, str], caplog: pytest.LogCaptureFixture
) -> None:
    assert client.post(FORGOT, json={"email": credentials["email"]}, headers=HEADERS).status_code == 202
    with patch("kairos.auth.password_reset_mail.send_reset_email") as send:
        send.side_effect = SMTPServerDisconnected("provider response with sensitive details")
        assert not deliver()
        send.assert_called_once()
        original_token = token_from_link(send.call_args.args[-1])
        assert deliver()
        send.assert_called_once()
        assert "SMTPServerDisconnected" in caplog.text
        assert "sensitive details" not in caplog.text
        assert original_token not in caplog.text

    assert request_and_deliver_token(client, credentials["email"]) != original_token
    response = client.post(
        RESET, json={"token": original_token, "password": NEW_PASSWORD}, headers=HEADERS
    )
    assert response.status_code == 400


def test_interrupted_delivery_retries_same_link_after_lease_expires(
    client: TestClient, credentials: dict[str, str]
) -> None:
    email = credentials["email"]
    assert client.post(FORGOT, json={"email": email}, headers=HEADERS).status_code == 202
    with patch("kairos.auth.password_reset_mail.send_reset_email", side_effect=SystemExit) as stopped:
        with pytest.raises(SystemExit):
            deliver()
    original_url = stopped.call_args.args[-1]

    with patch("kairos.auth.password_reset_mail.send_reset_email") as send:
        assert deliver()
        send.assert_not_called()
        with app.state.engine.begin() as connection:
            connection.execute(text("""
                UPDATE password_resets SET delivery_lease_until = now() - interval '1 second'
                FROM users WHERE users.id = password_resets.user_id AND users.email = :email
            """), {"email": email})
        assert deliver()
        send.assert_called_once()
        assert send.call_args.args[-1] == original_url
        assert deliver()
        send.assert_called_once()
    response = client.post(
        RESET, json={"token": token_from_link(original_url), "password": NEW_PASSWORD}, headers=HEADERS
    )
    assert response.status_code == 204


def test_late_smtp_failure_preserves_reclaimed_delivery(
    client: TestClient, credentials: dict[str, str]
) -> None:
    email = credentials["email"]
    assert client.post(FORGOT, json={"email": email}, headers=HEADERS).status_code == 202

    def retry_before_reporting_failure(_smtp: SMTPSettings, recipient: str, url: str) -> None:
        with app.state.engine.begin() as connection:
            connection.execute(text("""
                UPDATE password_resets SET delivery_lease_until = now() - interval '1 second'
                FROM users WHERE users.id = password_resets.user_id AND users.email = :email
            """), {"email": recipient})
        with patch("kairos.auth.password_reset_mail.send_reset_email") as retry:
            assert deliver()
            retry.assert_called_once_with(_smtp, recipient, url)
        raise SMTPServerDisconnected()

    with patch("kairos.auth.password_reset_mail.send_reset_email", side_effect=retry_before_reporting_failure) as send:
        assert not deliver()
    token = token_from_link(send.call_args.args[-1])
    assert client.post(RESET, json={"token": token, "password": NEW_PASSWORD}, headers=HEADERS).status_code == 204


def test_overlapping_delivery_runs_send_each_email_once(
    client: TestClient, credentials: dict[str, str]
) -> None:
    response = client.post(FORGOT, json={"email": credentials["email"]}, headers=HEADERS)
    assert response.status_code == 202
    claimed = Event()
    resume = Event()

    def pause_delivery(*_args: object) -> None:
        claimed.set()
        assert resume.wait(timeout=5)

    with (
        patch("kairos.auth.password_reset_mail.send_reset_email", side_effect=pause_delivery) as send,
        ThreadPoolExecutor(max_workers=1) as executor,
    ):
        first_run = executor.submit(deliver)
        try:
            assert claimed.wait(timeout=5)
            assert deliver()
            send.assert_called_once()
        finally:
            resume.set()
        assert first_run.result(timeout=5)


def test_reset_unavailable_without_auth_origin(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(app.state.settings, "auth_allowed_origin", None)
    assert client.post(FORGOT, json={"email": "user@example.com"}, headers=HEADERS).status_code == 503
    assert client.post(RESET, json={"token": "0" * 96, "password": NEW_PASSWORD}, headers=HEADERS).status_code == 503


@pytest.mark.parametrize("partial_config", [False, True])
def test_startup_requires_smtp(
    monkeypatch: pytest.MonkeyPatch, partial_config: bool
) -> None:
    for name in ("SMTP", "SMTP__HOST", "SMTP__PORT", "SMTP__SENDER", "SMTP__USERNAME", "SMTP__PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    if partial_config:
        monkeypatch.setenv("SMTP__HOST", "smtp.kairos.test")

    def load_settings() -> Settings:
        return Settings(
            _env_file=None,
            database_url="postgresql+psycopg://localhost/kairos_test",
            auth_allowed_origin=None,
            auth_jwt_signing_key=None,
        )

    with (
        patch("app.Settings", side_effect=load_settings),
        patch("app.create_database_engine") as create_engine,
        pytest.raises(ValidationError) as raised,
        TestClient(app),
    ):
        pass

    missing_fields = {issue["loc"] for issue in raised.value.errors() if issue["type"] == "missing"}
    if partial_config:
        assert missing_fields == {("smtp", "sender"), ("smtp", "username"), ("smtp", "password")}
    else:
        assert missing_fields == {("smtp",)}
    create_engine.assert_not_called()


def test_smtp_message_delivers_clickable_reset_link(smtp_settings: SMTPSettings) -> None:
    token = token_hex(48)
    reset_url = f"{ORIGIN}/reset-password#token={token}"
    with patch("kairos.auth.password_reset_mail.SMTP_SSL") as smtp:
        send_reset_email(smtp_settings, "recipient@example.com", reset_url)
    assert smtp.call_args.args == ("smtp.kairos.test", 465)
    relay = smtp.return_value.__enter__.return_value
    relay.login.assert_called_once_with(
        smtp_settings.username, smtp_settings.password.get_secret_value()
    )
    message = relay.send_message.call_args.args[0]
    assert message["To"] == "recipient@example.com"
    assert message["From"] == smtp_settings.sender
    # Round-trip the actual MIME payload so transfer encoding cannot break the link.
    sent = BytesParser(policy=policy.default).parsebytes(message.as_bytes(policy=policy.SMTP))
    assert reset_url in sent.get_body(preferencelist=("plain",)).get_content()
    assert (
        f'<a href="{reset_url}">Reset your Kairos password</a>'
        in sent.get_body(preferencelist=("html",)).get_content()
    )


def test_shared_smtp_can_be_configured_without_auth(smtp_settings: SMTPSettings) -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://localhost/kairos_test",
        auth_allowed_origin=None,
        auth_jwt_signing_key=None,
        smtp=smtp_settings,
    )
    assert settings.smtp == smtp_settings
    assert settings.get_password_reset_delivery() is None


def test_password_reset_requires_an_https_origin(smtp_settings: SMTPSettings) -> None:
    with pytest.raises(ValidationError, match="Use an HTTPS allowed origin"):
        Settings(
            _env_file=None,
            database_url="postgresql+psycopg://localhost/kairos_test",
            auth_allowed_origin="http://kairos.test",
            auth_jwt_signing_key=SIGNING_KEY,
            smtp=smtp_settings,
        )
