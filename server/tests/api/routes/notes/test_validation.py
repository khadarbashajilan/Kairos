"""Notes input boundaries, pagination parameters, and rejected edits."""

import json
from uuid import uuid4

from fastapi.testclient import TestClient

from . import HEADERS, NOTES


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


def test_invalid_edit_preserves_note(signed_in: TestClient) -> None:
    note = signed_in.post(NOTES, json={"title": "Private", "text": "Draft"}, headers=HEADERS).json()
    path = f"{NOTES}/{note['id']}"
    for invalid in [{"title": "Renamed"}, {"title": " ", "text": ""}]:
        assert signed_in.put(path, json=invalid, headers=HEADERS).status_code == 422
    assert signed_in.get(path).json() == note
