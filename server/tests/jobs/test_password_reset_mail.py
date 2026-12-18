"""Password reset delivery, recovery, and email content."""

from concurrent.futures import ThreadPoolExecutor
from email import policy
from email.parser import BytesParser
from secrets import token_hex
from smtplib import SMTPServerDisconnected
from threading import Event
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import app
from kairos.auth.password_reset_mail import send_reset_email
from kairos.config import SMTPSettings
from tests.utils.auth import ORIGIN
from tests.utils.password_reset import FORGOT, RESET, HEADERS, NEW_PASSWORD, deliver, token_from_link, request_and_deliver_token


def test_failed_smtp_delivery_requires_a_new_request_and_keeps_error_private(
    client: TestClient, reset_credentials: dict[str, str], caplog: pytest.LogCaptureFixture
) -> None:
    assert client.post(FORGOT, json={"email": reset_credentials["email"]}, headers=HEADERS).status_code == 202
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

    assert request_and_deliver_token(client, reset_credentials["email"]) != original_token
    response = client.post(
        RESET, json={"token": original_token, "password": NEW_PASSWORD}, headers=HEADERS
    )
    assert response.status_code == 400


def test_interrupted_delivery_retries_same_link_after_lease_expires(
    client: TestClient, reset_credentials: dict[str, str]
) -> None:
    email = reset_credentials["email"]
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
    client: TestClient, reset_credentials: dict[str, str]
) -> None:
    email = reset_credentials["email"]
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
    client: TestClient, reset_credentials: dict[str, str]
) -> None:
    response = client.post(FORGOT, json={"email": reset_credentials["email"]}, headers=HEADERS)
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
