"""Account-owned note reads and writes."""

import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import app
from kairos.api.dependencies import get_engine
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


def test_edit_and_delete_independently(
    signed_in: TestClient, credentials: dict[str, str], reset_credentials: dict[str, str]
) -> None:
    """Verify an owner can reopen the surviving edit after another account signs in."""
    original = {"title": "Original", "text": "Draft"}
    keep = signed_in.post(NOTES, json=original, headers=HEADERS).json()
    discard = signed_in.post(NOTES, json=original, headers=HEADERS).json()
    keep_path = f"{NOTES}/{keep['id']}"
    discard_path = f"{NOTES}/{discard['id']}"
    timestamps = text("SELECT created_at, updated_at FROM notes WHERE id = :id")
    with app.state.engine.connect() as connection:
        before = connection.execute(timestamps, {"id": keep["id"]}).one()

    edited = {"title": "Renamed", "text": ""}
    saved = signed_in.put(keep_path, json=edited, headers=HEADERS)
    assert saved.status_code == 200
    expected = {"id": keep["id"], **edited}
    assert saved.json() == expected
    with app.state.engine.connect() as connection:
        after = connection.execute(timestamps, {"id": keep["id"]}).one()
    assert after.created_at == before.created_at
    assert after.updated_at > before.updated_at
    assert signed_in.get(discard_path).json() == discard

    deleted = signed_in.delete(discard_path, headers=HEADERS)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert signed_in.delete(discard_path, headers=HEADERS).status_code == 404
    assert signed_in.get(discard_path).status_code == 404
    assert signed_in.post("/api/auth/logout", headers=HEADERS).status_code == 204
    assert signed_in.post(LOGIN, json=reset_credentials, headers=HEADERS).status_code == 200
    assert signed_in.get(NOTES).json() == []
    assert signed_in.get(keep_path).status_code == 404
    assert signed_in.post("/api/auth/logout", headers=HEADERS).status_code == 204
    assert signed_in.post(LOGIN, json=credentials, headers=HEADERS).status_code == 200
    assert signed_in.get(keep_path).json() == expected
    assert signed_in.get(NOTES).json() == [{"id": keep["id"], "title": "Renamed"}]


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


def test_invalid_edit_preserves_note(signed_in: TestClient) -> None:
    note = signed_in.post(NOTES, json={"title": "Private", "text": "Draft"}, headers=HEADERS).json()
    path = f"{NOTES}/{note['id']}"
    for invalid in [{"title": "Renamed"}, {"title": " ", "text": ""}]:
        assert signed_in.put(path, json=invalid, headers=HEADERS).status_code == 422
    assert signed_in.get(path).json() == note


def test_database_write_failure_preserves_note(
    signed_in: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Let PostgreSQL reject the edit while session lookup and note reads still work."""
    created = signed_in.post(NOTES, json={"title": "Saved", "text": "First version"}, headers=HEADERS)
    assert created.status_code == 201
    note = created.json()
    path = f"{NOTES}/{note['id']}"

    read_only = app.state.engine.execution_options(postgresql_readonly=True)
    with monkeypatch.context() as patch:
        patch.setitem(app.dependency_overrides, get_engine, lambda: read_only)
        assert signed_in.get(path).json() == note
        response = signed_in.put(path, json={"title": "Changed", "text": "Second version"}, headers=HEADERS)
    assert response.status_code == 503
    assert response.json() == {"detail": "Database temporarily unavailable."}
    assert signed_in.get(path).json() == note
