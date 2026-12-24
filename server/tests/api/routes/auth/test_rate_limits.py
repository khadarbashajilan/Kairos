"""Attempt limits on the authentication endpoints."""

from time import monotonic
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app import app
from tests.utils.auth import LOGIN, ME, ORIGIN

HEADERS = {"Origin": ORIGIN}
AUTH = "/api/auth"


def from_address(address: str) -> TestClient:
    """Send requests to the already started app as another client address."""
    return TestClient(app, base_url=ORIGIN, client=(address, 50000))


@pytest.mark.parametrize(
    ("path", "allowed"),
    [("login", 10), ("verify-email", 10), ("resend-code", 10), ("register", 5), ("forgot-password", 5), ("reset-password", 10)],
)
def test_one_address_is_limited(client: TestClient, path: str, allowed: int) -> None:
    statuses = [client.post(f"{AUTH}/{path}", json={}, headers=HEADERS).status_code for _ in range(allowed)]
    assert 429 not in statuses

    response = client.post(f"{AUTH}/{path}", json={}, headers=HEADERS)

    assert response.status_code == 429
    assert response.json() == {"detail": "Too many attempts. Wait a few minutes and try again."}
    assert response.headers["retry-after"] == "60"
    assert from_address("203.0.113.9").post(f"{AUTH}/{path}", json={}, headers=HEADERS).status_code != 429


def test_the_limit_lifts_after_its_window(client: TestClient) -> None:
    for _ in range(11):
        response = client.post(LOGIN, json={}, headers=HEADERS)
    assert response.status_code == 429

    with patch("kairos.auth.rate_limit.monotonic", return_value=monotonic() + 61):
        assert client.post(LOGIN, json={}, headers=HEADERS).status_code == 422


def test_session_checks_are_not_limited(client: TestClient) -> None:
    assert all(client.get(ME).status_code == 401 for _ in range(30))
