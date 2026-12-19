"""Public Notes contracts and validation for plain-text editor input."""

import re
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


MAX_TEXT_UTF16_UNITS = 2000
UNPAIRED_SURROGATE = re.compile(r"[\ud800-\udfff]")
# ECMAScript whitespace and line terminators used by the editor's trim().
EDITOR_WHITESPACE = (
    "\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006"
    "\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
)


class NoteInput(BaseModel):
    """Full editor submission for creation or replacement. Both fields are required."""

    model_config = ConfigDict(extra="forbid", strict=True)

    title: Annotated[str, Field(min_length=1)]
    text: Annotated[
        str,
        Field(
            max_length=MAX_TEXT_UTF16_UNITS,
            description=f"Limited to {MAX_TEXT_UTF16_UNITS:,} UTF-16 code units before trimming.",
        ),
    ]

    @field_validator("title", "text")
    @classmethod
    def validate_storable_text(cls, value: str) -> str:
        """Reject null characters and unpaired surrogates before storing text in PostgreSQL."""
        if "\x00" in value:
            raise ValueError("Notes cannot contain null characters.")
        if UNPAIRED_SURROGATE.search(value):
            raise ValueError("Notes must contain valid Unicode text.")
        return value

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        """Trim editor whitespace and reject empty or whitespace-only titles."""
        title = value.strip(EDITOR_WHITESPACE)
        if not title.strip():
            raise ValueError("Enter a note title.")
        return title

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        """Count UTF-16 units before trimming so the limit matches the browser editor."""
        if len(value.encode("utf-16-le")) // 2 > MAX_TEXT_UTF16_UNITS:
            raise ValueError(f"Keep the note at {MAX_TEXT_UTF16_UNITS} characters or fewer.")
        return value.strip(EDITOR_WHITESPACE)


class NoteSummary(BaseModel):
    """List entry containing the saved note's ID and title."""

    id: UUID
    title: str


class Note(NoteSummary):
    """Saved note including its plain-text body."""

    text: str
