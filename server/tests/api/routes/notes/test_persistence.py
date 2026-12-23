"""Note creation, retrieval, edits, deletion, and failed transactions."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import app
from kairos.api.dependencies import get_engine
from tests.utils.auth import LOGIN
from . import HEADERS, NOTES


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
        assert page.json() == [{"id": note["id"], "title": "Journal", "preview": note["text"]}]
        opened = signed_in.get(f"{NOTES}/{note['id']}")
        assert opened.status_code == 200
        assert opened.json() == note
    assert signed_in.get(NOTES, params={"offset": 2}).json() == []


def test_list_shortens_long_text(signed_in: TestClient) -> None:
    """The list carries only the start of a long note, counting an emoji as one character."""
    long_text = "😀" + "a" * 239 + "end"
    created = signed_in.post(NOTES, json={"title": "Long", "text": long_text}, headers=HEADERS)
    assert created.status_code == 201
    (summary,) = signed_in.get(NOTES).json()
    assert summary == {"id": created.json()["id"], "title": "Long", "preview": "😀" + "a" * 239}
    assert signed_in.get(f"{NOTES}/{summary['id']}").json()["text"] == long_text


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
    assert signed_in.get(NOTES).json() == [{"id": keep["id"], "title": "Renamed", "preview": expected["text"]}]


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
