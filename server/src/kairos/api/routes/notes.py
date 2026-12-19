"""Manage the signed-in account's notes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.engine import Engine

from kairos.api.dependencies import get_engine, require_account_id
from kairos.notes import service
from kairos.notes.schemas import Note, NoteInput, NoteSummary


router = APIRouter()
AccountId = Annotated[UUID, Depends(require_account_id)]
Database = Annotated[Engine, Depends(get_engine)]


def _note_not_found() -> HTTPException:
    """Use the same 404 for a missing note and one owned by another account."""
    return HTTPException(status.HTTP_404_NOT_FOUND, "Note not found.", headers={"Cache-Control": "no-store"})


@router.post("", response_model=Note, status_code=status.HTTP_201_CREATED)
def create_note(note: NoteInput, account_id: AccountId, engine: Database) -> Note:
    """Save a new note under the signed-in account and return it with its assigned ID."""
    return service.create_note(engine, account_id, note)


@router.get("", response_model=list[NoteSummary])
def list_notes(
    account_id: AccountId,
    engine: Database,
    response: Response,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=2**63 - 1)] = 0,
) -> list[NoteSummary]:
    """List the account's note summaries oldest first, using the ID to break creation-time ties."""
    response.headers["Cache-Control"] = "no-store"
    return service.list_notes(engine, account_id, limit=limit, offset=offset)


@router.get("/{id}", response_model=Note)
def open_note(id: UUID, account_id: AccountId, engine: Database, response: Response) -> Note:
    """Return the full note, or 404 if the signed-in account has no note with this ID."""
    response.headers["Cache-Control"] = "no-store"
    note = service.open_note(engine, account_id, id)
    if note is None:
        raise _note_not_found()
    return note


@router.put("/{id}", response_model=Note)
def update_note(id: UUID, note: NoteInput, account_id: AccountId, engine: Database) -> Note:
    """Replace the title and text of an existing note and refresh its last-edit time."""
    saved = service.update_note(engine, account_id, id, note)
    if saved is None:
        raise _note_not_found()
    return saved


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_note(id: UUID, account_id: AccountId, engine: Database) -> Response:
    """Delete the account's note and return 204. A repeated delete returns 404."""
    if not service.delete_note(engine, account_id, id):
        raise _note_not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
