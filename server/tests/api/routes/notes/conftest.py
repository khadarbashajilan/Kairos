"""Fixtures shared across Notes route tests."""

import pytest
from fastapi.testclient import TestClient

from tests.utils.auth import LOGIN
from . import HEADERS


@pytest.fixture
def signed_in(client: TestClient, credentials: dict[str, str]) -> TestClient:
    """Sign in the test account and retain its session cookie for Notes requests."""
    assert client.post(LOGIN, json=credentials, headers=HEADERS).status_code == 200
    return client
