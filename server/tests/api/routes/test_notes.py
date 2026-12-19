"""Account-owned note creation, listing, and retrieval."""

import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.utils.auth import LOGIN, ORIGIN


NOTES = "/api/notes"
HEADERS = {"Origin": ORIGIN}


@pytest.fixture
def signed_in(client: TestClient, credentials: dict[str, str]) -> TestClient:
    assert client.post(LOGIN, json=credentials, headers=HEADERS).status_code == 200
    return client


def test_create_list_and_open(signed_in: TestClient) -> None:
    assert signed_in.get(NOTES).json() == []
    notes = []
    for body, expected in [(" \ufeff first\nline  ", "first\nline"), ("", "")]:
        response = signed_in.post(NOTES, json={"title": " \ufeff Journal \ufeff ", "text": body}, headers=HEADERS)
        assert response.status_code == 201
        note = response.json()
        assert note == {"id": note["id"], "title": "Journal", "text": expected}
        notes.append(note)

    assert notes[0]["id"] != notes[1]["id"]
    for offset, note in enumerate(notes):
        page = signed_in.get(NOTES, params={"limit": 1, "offset": offset})
        assert page.status_code == 200
        assert page.json() == [{"id": note["id"], "title": "Journal"}]
        opened = signed_in.get(f"{NOTES}/{note['id']}")
        assert opened.status_code == 200
        assert opened.json() == note
    assert signed_in.get(NOTES, params={"offset": 2}).json() == []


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


def test_note_input_boundaries(signed_in: TestClient) -> None:
    # One astral character occupies two editor code units.
    at_limit = "😀" * 1000
    for invalid in [
        {"title": " ", "text": ""},
        {"title": " \ufeff ", "text": ""},
        {"title": "bad\ud800", "text": ""},
        {"title": "Bad", "text": "bad\udfff"},
        {"title": None, "text": ""},
        {"title": "Bad", "text": 42},
        {"title": "Bad", "text": at_limit + " "},
        {"title": "Bad", "text": "contains\x00null"},
        {"title": "Bad", "text": "", "user_id": str(uuid4())},
        {"title": "Missing text"},
    ]:
        # Escape non-ASCII so malformed Unicode reaches the API as valid JSON bytes.
        response = signed_in.post(
            NOTES, content=json.dumps(invalid), headers={**HEADERS, "Content-Type": "application/json"}
        )
        assert response.status_code == 422
    assert signed_in.get(NOTES).json() == []
    response = signed_in.post(NOTES, json={"title": "Boundary", "text": at_limit}, headers=HEADERS)
    assert response.status_code == 201
    assert response.json()["text"] == at_limit


def test_invalid_read_parameters(signed_in: TestClient) -> None:
    for query in [{"limit": 0}, {"limit": 101}, {"offset": -1}]:
        assert signed_in.get(NOTES, params=query).status_code == 422
    assert signed_in.get(f"{NOTES}/invalid-id").status_code == 422
