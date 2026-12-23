/** Notes page. Shows the board of sticky notes, or the one that is open. */
import { useEffect, useRef } from "react";
import { useNavigate, useParams } from "react-router";
import { useDocumentTitle } from "../../shared/hooks/useDocumentTitle";
import { Button } from "../../shared/ui/controls";
import { PageHeader } from "../../shared/ui/PageHeader";
import { useSession } from "../auth/useSession";
import { summarize, type Note } from "./api";
import { NoteBoard, noteElementId } from "./board/NoteBoard";
import { useNoteList } from "./board/useNoteList";
import { NoteEditor } from "./open-note/NoteEditor";
import { SavedNote } from "./open-note/SavedNote";
import { useNotePreview } from "./open-note/useNotePreview";
import { useLeaveGuard } from "./useLeaveGuard";
import { useSignOut } from "./useSignOut";
import "./workspace.css";

/** The ID in the URL when writing a note that has not been saved. */
const newNoteId = "new";

/**
 * Shows the note named in the URL, a blank one at `/notes/new`, or the whole board at `/notes`.
 * `RequireSession` makes sure the user is signed in before this renders.
 */
export function Workspace() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { session } = useSession();
  const guard = useLeaveGuard();
  const preview = useNotePreview();
  const { list, page, setPage, refresh } = useNoteList(guard);
  const { signOut, signingOut, error: signOutError } = useSignOut(guard, preview.discard);
  const newNoteLink = useRef<HTMLAnchorElement>(null);
  const previousId = useRef(id);

  useDocumentTitle(id === newNoteId ? "New note" : "Notes");

  useEffect(() => {
    // The router has already confirmed leaving the last note, so its changes no longer need protecting.
    guard.setDirty(false);
    // Closing a note removes whatever had focus, so return to its place on the board.
    if (previousId.current && !id) {
      (document.getElementById(noteElementId(previousId.current)) ?? newNoteLink.current)?.focus();
    }
    previousId.current = id;
  }, [guard, id]);

  function closeNote() {
    void navigate("/notes");
  }

  function handleSaved(note: Note) {
    refresh(notes => notes.map(entry => entry.id === note.id ? summarize(note) : entry));
    closeNote();
  }

  function handleDeleted(deletedId: string) {
    refresh(notes => notes.filter(entry => entry.id !== deletedId));
    void navigate("/notes", { replace: true });
  }

  /** The note named in the URL. */
  function renderOpenNote(openId: string) {
    const actions = { guard, onSaved: handleSaved, onDeleted: handleDeleted, onClose: closeNote };
    if (openId === newNoteId) return <NoteEditor {...actions} />;
    const title = list.state === "ready" ? list.value.find(note => note.id === openId)?.title : undefined;
    return <SavedNote key={openId} id={openId} title={title} select={preview.select} {...actions} />;
  }

  return (
    <div className="workspace">
      <PageHeader>
        <nav aria-label="Workspace actions">
          {session.status === "signedIn" && <span className="account-email">{session.account.email}</span>}
          <Button variant="secondary" disabled={signingOut} onClick={signOut}>
            {signingOut ? "Signing out…" : "Sign out"}
          </Button>
        </nav>
      </PageHeader>
      {signOutError && <p role="alert">{signOutError}</p>}
      <main inert={signingOut}>
        {id
          ? renderOpenNote(id)
          : <NoteBoard list={list} page={page} onPageChange={setPage} onRetry={() => refresh()}
              onPreview={preview.prepare} newNoteLink={newNoteLink} />}
      </main>
    </div>
  );
}
