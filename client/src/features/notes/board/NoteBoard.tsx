/** Board of sticky notes. */
import type { Ref } from "react";
import { Link } from "react-router";
import { errorMessage } from "../../../shared/api/http";
import { Button } from "../../../shared/ui/controls";
import { pageSize, type NoteSummary } from "../api";
import type { LoadState } from "../loadState";
import { stickyTone } from "../stickyTone";
import "../sticky.css";
import "./board.css";

/** The HTML ID of a note on the board, used to return focus to it. */
export const noteElementId = (id: string) => `note-${id}`;

type NoteBoardProps = {
  /** Holds one extra note when there is a next page. See `listNotes`. */
  list: LoadState<NoteSummary[]>;
  /** Page number, starting from zero. */
  page: number;
  onPageChange: (page: number) => void;
  onRetry: () => void;
  /** Called when the user points at or focuses a note. */
  onPreview: (id: string) => void;
  /** Receives the link that starts a new note. */
  newNoteLink: Ref<HTMLAnchorElement>;
};

/** Shows a page of notes. The first square starts a new note and is there even while the rest load or fail. */
export function NoteBoard({ list, page, onPageChange, onRetry, onPreview, newNoteLink }: NoteBoardProps) {
  const notes = list.state === "ready" ? list.value : [];
  const empty = list.state === "ready" && notes.length === 0 && page === 0;

  return (
    <>
      <h1 className="board-title">Notes</h1>
      {list.state === "loading" && <p className="board-message" role="status">Loading notes…</p>}
      {list.state === "failed" && (
        <div className="board-message">
          <p role="alert">{errorMessage(list.error)}</p>
          <Button onClick={onRetry}>Retry</Button>
        </div>
      )}
      <ul className="board">
        <li>
          <Link ref={newNoteLink} to="/notes/new" className="blank-sticky" title="New note"
            aria-label={empty ? undefined : "New note"}>
            <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2v12M2 8h12" /></svg>
            {empty && "Write your first note"}
          </Link>
        </li>
        {notes.slice(0, pageSize).map(note => <StickyNote key={note.id} note={note} onPreview={onPreview} />)}
      </ul>
      <BoardPages page={page} hasNext={notes.length > pageSize} onPageChange={onPageChange} />
    </>
  );
}

type StickyNoteProps = { note: NoteSummary; onPreview: (id: string) => void };

/** One note on the board. It links to the full note. */
function StickyNote({ note, onPreview }: StickyNoteProps) {
  const preview = () => onPreview(note.id);
  return (
    <li>
      <Link id={noteElementId(note.id)} to={`/notes/${note.id}`} className="sticky" data-tone={stickyTone(note.id)}
        aria-label={note.title} onPointerEnter={preview} onFocus={preview}>
        <strong>{note.title}</strong>
        {note.preview && <span>{note.preview}</span>}
      </Link>
    </li>
  );
}

type BoardPagesProps = { page: number; hasNext: boolean; onPageChange: (page: number) => void };

/** Previous and next buttons. Hidden when everything fits on one page. */
function BoardPages({ page, hasNext, onPageChange }: BoardPagesProps) {
  if (page === 0 && !hasNext) return null;
  return (
    <nav className="board-pages" aria-label="Board pages">
      <Button variant="secondary" disabled={page === 0} onClick={() => onPageChange(page - 1)}>Previous</Button>
      <Button variant="secondary" disabled={!hasNext} onClick={() => onPageChange(page + 1)}>Next</Button>
    </nav>
  );
}
