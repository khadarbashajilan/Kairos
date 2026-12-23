/** Loads a saved note and opens it for editing. */
import { useEffect, useState } from "react";
import { errorMessage, isSignedOut } from "../../../shared/api/http";
import { Button, ButtonLink } from "../../../shared/ui/controls";
import { signInPath } from "../../auth/returnPath";
import type { Note } from "../api";
import type { LoadState } from "../loadState";
import { NoteEditor, type NoteEditorProps } from "./NoteEditor";
import { OpenSticky } from "./OpenSticky";
import type { NotePreview } from "./useNotePreview";

type SavedNoteProps = Omit<NoteEditorProps, "note"> & {
  id: string;
  /** Title from the board, shown while the note itself is loading. */
  title?: string;
  /** Reads the note, reusing its preview if there is one. */
  select: NotePreview["select"];
};

/** Shows one note. Give it a `key` of the note's ID so each note starts fresh. */
export function SavedNote({ id, title, select, onClose, ...editorProps }: SavedNoteProps) {
  const [note, setNote] = useState<LoadState<Note>>({ state: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const { controller, result } = select(id);
    setNote({ state: "loading" });
    result.then(value => {
      if (!controller.signal.aborted) setNote({ state: "ready", value });
    }).catch(error => {
      if (!controller.signal.aborted) setNote({ state: "failed", error });
    });
    return () => controller.abort();
  }, [id, attempt, select]);

  if (note.state === "ready") return <NoteEditor note={note.value} onClose={onClose} {...editorProps} />;

  return (
    <OpenSticky id={id} onClickOutside={onClose} onEscape={onClose}>
      {note.state === "loading" && (
        <div className="opening-note">
          {title && <h1>{title}</h1>}
          <p role="status">Opening note…</p>
        </div>
      )}
      {note.state === "failed" && (
        <div>
          <p role="alert">{errorMessage(note.error)}</p>
          <div className="button-row">
            {isSignedOut(note.error)
              ? <ButtonLink to={signInPath(`/notes/${id}`)}>Sign in again</ButtonLink>
              : <Button onClick={() => setAttempt(attempt + 1)}>Retry</Button>}
            <Button variant="secondary" onClick={onClose}>Back</Button>
          </div>
        </div>
      )}
    </OpenSticky>
  );
}
