"""Account ownership and origin requirements for Notes requests."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.utils.auth import LOGIN
from . import HEADERS, NOTES


def test_notes_are_private(signed_in: TestClient, reset_credentials: dict[str, str]) -> None:
    created = signed_in.post(NOTES, json={"title": "Private", "text": "entry"}, headers=HEADERS)
    assert created.status_code == 201
    path = f"{NOTES}/{created.json()['id']}"
    signed_in.cookies.clear()
    assert signed_in.get(path).status_code == 401
    assert signed_in.post(NOTES, json={"title": "X", "text": ""}, headers=HEADERS).status_code == 401
    assert signed_in.post(LOGIN, json=reset_credentials, headers=HEADERS).status_code == 200
    assert signed_in.get(NOTES).json() == []
    foreign = signed_in.get(path)
    missing = signed_in.get(f"{NOTES}/{uuid4()}")
    assert foreign.status_code == missing.status_code == 404
    assert foreign.json() == missing.json()


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_write_requires_owner_and_origin(
    signed_in: TestClient, credentials: dict[str, str], reset_credentials: dict[str, str], method: str
) -> None:
    note = signed_in.post(NOTES, json={"title": "Private", "text": "Draft"}, headers=HEADERS).json()
    path = f"{NOTES}/{note['id']}"
    payload = {"title": "Changed", "text": ""} if method == "PUT" else None

    for headers in [{}, {"Origin": "https://other.test"}]:
        assert signed_in.request(method, path, headers=headers, json=payload).status_code == 403
    signed_in.cookies.clear()
    assert signed_in.request(method, path, headers=HEADERS, json=payload).status_code == 401
    assert signed_in.post(LOGIN, json=reset_credentials, headers=HEADERS).status_code == 200
    for target in [path, f"{NOTES}/{uuid4()}"]:
        response = signed_in.request(method, target, headers=HEADERS, json=payload)
        assert response.status_code == 404
        assert response.json() == {"detail": "Note not found."}
    assert signed_in.request(method, f"{NOTES}/invalid", headers=HEADERS, json=payload).status_code == 422

    signed_in.cookies.clear()
    assert signed_in.post(LOGIN, json=credentials, headers=HEADERS).status_code == 200
    assert signed_in.get(path).json() == note
