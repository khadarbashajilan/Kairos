"""Account-scoped note reads and transactional writes."""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Engine

from kairos.notes.schemas import PREVIEW_CHARACTERS, Note, NoteInput, NoteSummary


def create_note(engine: Engine, account_id: UUID, note: NoteInput) -> Note:
    """Insert a note for the account and return its saved fields after commit."""
    with engine.begin() as connection:
        row = connection.execute(
            text("""
                INSERT INTO notes (user_id, title, body) VALUES (:account_id, :title, :body)
                RETURNING id, title, body AS text
            """),
            {"account_id": account_id, "title": note.title, "body": note.text},
        ).mappings().one()
        return Note.model_validate(row)


def list_notes(engine: Engine, account_id: UUID, *, limit: int, offset: int) -> list[NoteSummary]:
    """Read one page of the account's notes in creation order, breaking ties by ID."""
    with engine.connect() as connection:
        rows = connection.execute(
            text("""
                SELECT id, title, left(body, :preview_characters) AS preview FROM notes WHERE user_id = :account_id
                ORDER BY created_at, id LIMIT :limit OFFSET :offset
            """),
            {
                "account_id": account_id,
                "preview_characters": PREVIEW_CHARACTERS,
                "limit": limit,
                "offset": offset,
            },
        ).mappings()
        return [NoteSummary.model_validate(row) for row in rows]


def open_note(engine: Engine, account_id: UUID, note_id: UUID) -> Note | None:
    """Read the full note, returning None if it does not belong to the account or is missing."""
    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT id, title, body AS text FROM notes WHERE user_id = :account_id AND id = :id"),
            {"account_id": account_id, "id": note_id},
        ).mappings().one_or_none()
        return Note.model_validate(row) if row is not None else None


def update_note(engine: Engine, account_id: UUID, note_id: UUID, note: NoteInput) -> Note | None:
    """Replace an owned note and refresh its edit time. Return None if no owned row matches."""
    with engine.begin() as connection:
        row = connection.execute(
            text("""
                UPDATE notes SET title = :title, body = :body, updated_at = clock_timestamp()
                WHERE user_id = :account_id AND id = :id
                RETURNING id, title, body AS text
            """),
            {"account_id": account_id, "id": note_id, "title": note.title, "body": note.text},
        ).mappings().one_or_none()
        return Note.model_validate(row) if row is not None else None


def delete_note(engine: Engine, account_id: UUID, note_id: UUID) -> bool:
    """Delete one owned note and return whether the deletion took effect."""
    with engine.begin() as connection:
        result = connection.execute(
            text("DELETE FROM notes WHERE user_id = :account_id AND id = :id"),
            {"account_id": account_id, "id": note_id},
        )
        return result.rowcount == 1
