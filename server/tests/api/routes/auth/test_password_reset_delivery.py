"""Delivery, deduplication, and retry behavior for password reset requests."""

from concurrent.futures import ThreadPoolExecutor
from smtplib import SMTPServerDisconnected
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from .password_reset import FORGOT, HEADERS, NEW_PASSWORD, RESET, request_token, token_from_link


def test_requests_have_same_response_and_send_one_email(
    client: TestClient, reset_credentials: dict[str, str]
) -> None:
    email = reset_credentials["email"]
    with patch("kairos.auth.password_reset.send_reset_email") as send:
        with ThreadPoolExecutor(max_workers=2) as executor:
            requests = [
                executor.submit(client.post, FORGOT, json={"email": email.upper()}, headers=HEADERS)
                for _ in range(2)
            ]
            responses = [request.result(timeout=5) for request in requests]
        responses.append(
            client.post(FORGOT, json={"email": f"{uuid4().hex}@example.com"}, headers=HEADERS)
        )

        responses.append(client.post(FORGOT, json={"email": email}, headers=HEADERS))
        send.assert_called_once()
        assert send.call_args.args[1] == email

    for response in responses:
        assert response.status_code == 202, response.text
        assert response.content == b""
        assert response.headers["cache-control"] == "no-store"


def test_failed_delivery_allows_retry_and_keeps_error_private(
    client: TestClient, reset_credentials: dict[str, str], caplog: pytest.LogCaptureFixture
) -> None:
    email = reset_credentials["email"]
    with patch(
        "kairos.auth.password_reset.send_reset_email",
        side_effect=SMTPServerDisconnected("private relay details"),
    ) as send:
        response = client.post(FORGOT, json={"email": email}, headers=HEADERS)
    assert response.status_code == 202
    assert response.content == b""
    token = token_from_link(send.call_args.args[-1])
    assert "SMTPServerDisconnected" in caplog.text
    assert "private relay details" not in caplog.text
    assert token not in caplog.text
    invalid = client.post(RESET, json={"token": token, "password": NEW_PASSWORD}, headers=HEADERS)
    assert invalid.status_code == 400
    assert request_token(client, email) != token
