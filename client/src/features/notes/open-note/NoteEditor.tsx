/** Sticky note to write on, for a new note or a saved one. */
import { useEffect, useEffectEvent, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { errorMessage, isSignedOut } from "../../../shared/api/http";
import { useTouchScreen } from "../../../shared/hooks/useTouchScreen";
import { Button, ButtonLink, Textarea } from "../../../shared/ui/controls";
import { deleteNote, saveNote, type Draft, type Note } from "../api";
import type { LeaveGuard } from "../useLeaveGuard";
import { OpenSticky } from "./OpenSticky";

/** Matches the server's limit. Both count UTF-16 units, as `maxLength` does. */
const maxTextLength = 2000;

export type NoteEditorProps = {
  /** The note to edit. Leave it out to write a new one. */
  note?: Note;
  /** Told about unsaved changes and requests in progress. */
  guard: LeaveGuard;
  onSaved: (note: Note) => void;
  onDeleted: (id: string) => void;
  /** Return to the board without saving. */
  onClose: () => void;
};

/**
 * Holds the draft until it is saved. A failed save or delete keeps the draft and shows why.
 *
 * With a keyboard, Enter or a click outside saves and closes, and Escape closes without saving.
 * On touch screens Enter starts a new line, so Back and Save buttons are shown.
 */
export function NoteEditor({ note, guard, onSaved, onDeleted, onClose }: NoteEditorProps) {
  const saved: Draft = { title: note?.title ?? "", text: note?.text ?? "" };
  const [draft, setDraft] = useState(saved);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<unknown>();
  const [titleMissing, setTitleMissing] = useState(false);
  const touch = useTouchScreen();
  const titleInput = useRef<HTMLTextAreaElement>(null);
  const textInput = useRef<HTMLTextAreaElement>(null);

  const differs = (value: Draft) => value.title !== saved.title || value.text !== saved.text;
  const dirty = differs(draft);

  const focusOnOpen = useEffectEvent(() => {
    if (!note) {
      titleInput.current?.focus();
    } else if (!touch) {
      // Continue where the text ends. Skipped on touch, where focus would cover the note with a keyboard.
      const end = note.text.length;
      textInput.current?.focus({ preventScroll: true });
      textInput.current?.setSelectionRange(end, end);
    }
  });

  useEffect(() => focusOnOpen(), []);

  function edit(change: Partial<Draft>) {
    const next = { ...draft, ...change };
    setDraft(next);
    guard.setDirty(differs(next));
    setError(undefined);
    setTitleMissing(false);
  }

  /** Run a request with the form locked. On success, clear the guard so `onSuccess` is free to navigate. */
  async function run<T>(action: () => Promise<T>, onSuccess: (result: T) => void) {
    setPending(true);
    guard.setBusy(true);
    setError(undefined);
    try {
      const result = await action();
      guard.setDirty(false);
      guard.setBusy(false);
      onSuccess(result);
    } catch (cause) {
      setError(cause);
    } finally {
      setPending(false);
      guard.setBusy(false);
    }
  }

  /** Save any changes and close. A note with text but no title stays open and asks for one. */
  function finish() {
    if (pending) return;
    const blank = !draft.title.trim() && !draft.text.trim();
    if (!dirty || (!note && blank)) {
      guard.setDirty(false);
      onClose();
    } else if (!draft.title.trim()) {
      setTitleMissing(true);
      titleInput.current?.focus();
    } else {
      void run(() => saveNote(note?.id, draft), onSaved);
    }
  }

  /** Close without saving, after checking that is intended. */
  function discard() {
    if (pending || (dirty && !window.confirm("Discard unsaved changes?"))) return;
    guard.setDirty(false);
    onClose();
  }

  function remove() {
    if (!note || pending || !window.confirm(`Delete “${saved.title}”? This cannot be undone.`)) return;
    void run(() => deleteNote(note.id), () => onDeleted(note.id));
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    finish();
  }

  /** Enter saves, except on touch screens. Shift + Enter, and Enter while composing a character, still type. */
  function handleTextKey(event: KeyboardEvent) {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing || touch) return;
    event.preventDefault();
    if (!event.repeat) finish();
  }

  /** Titles have one line, so on touch screens Enter moves on to the text. */
  function handleTitleKey(event: KeyboardEvent) {
    if (event.key === "Enter" && !event.nativeEvent.isComposing && (touch || event.shiftKey)) {
      event.preventDefault();
      textInput.current?.focus();
    } else {
      handleTextKey(event);
    }
  }

  return (
    <OpenSticky id={note?.id ?? "new"} onClickOutside={finish} onEscape={discard}>
      <form className="editor" onSubmit={handleSubmit}>
        {touch && (
          <header>
            <Button variant="secondary" disabled={pending} onClick={discard}>Back</Button>
            <Button type="submit" disabled={pending || !dirty}>Save note</Button>
          </header>
        )}

        {/* A text area so that long titles wrap. Pasted line breaks become spaces. */}
        <Textarea className="note-title" aria-label="Title" ref={titleInput} value={draft.title} rows={1}
          placeholder="Untitled note" disabled={pending} aria-invalid={titleMissing} onKeyDown={handleTitleKey}
          onChange={event => edit({ title: event.target.value.replace(/[\r\n]+/g, " ") })} />
        <Textarea className="note-body" aria-label="Note" ref={textInput} value={draft.text} maxLength={maxTextLength}
          placeholder="Start writing…" disabled={pending} onKeyDown={handleTextKey}
          onChange={event => edit({ text: event.target.value })} />

        {titleMissing && <p role="alert">Add a title to save this note.</p>}
        {error != null && (
          <p role="alert">
            {errorMessage(error)}{" "}
            {isSignedOut(error) && <ButtonLink variant="secondary" to="/login">Sign in again</ButtonLink>}
          </p>
        )}

        <footer>
          <small>
            {draft.text.length.toLocaleString()} / {maxTextLength.toLocaleString()} characters{" "}
            <span role="status">{pending ? "· Working…" : dirty && "· Unsaved"}</span>
            {!touch && <span className="key-hint">Enter to save, Shift + Enter for a new line</span>}
          </small>
          {note && <Button variant="destructive" disabled={pending} onClick={remove}>Delete note</Button>}
        </footer>
      </form>
    </OpenSticky>
  );
}
