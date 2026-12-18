"""Helpers for requesting and delivering password reset links."""

from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient

from app import app
from kairos.auth.password_reset_mail import deliver_pending_resets
from tests.utils.auth import ORIGIN


FORGOT = "/api/auth/forgot-password"
RESET = "/api/auth/reset-password"
HEADERS = {"Origin": ORIGIN}
NEW_PASSWORD = "new-test-password1!"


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
