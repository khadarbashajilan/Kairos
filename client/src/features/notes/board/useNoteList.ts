/** Loads the notes on the board and tracks which page of it is showing. */
import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { isSignedOut } from "../../../shared/api/http";
import { signInPath } from "../../auth/returnPath";
import { listNotes, type NoteSummary } from "../api";
import type { LoadState } from "../loadState";
import type { LeaveGuard } from "../useLeaveGuard";

/**
 * Load the current page of notes, and again after `refresh`, which keeps showing the notes it has meanwhile.
 * If the session has ended, open the sign-in page, unless that would lose unsaved changes.
 */
export function useNoteList(guard: LeaveGuard) {
  const navigate = useNavigate();
  const [page, setPageNumber] = useState(0);
  const [revision, setRevision] = useState(0);
  const [list, setList] = useState<LoadState<NoteSummary[]>>({ state: "loading" });

  const setPage = useCallback((next: number) => {
    setList({ state: "loading" });
    setPageNumber(next);
  }, []);

  /** Load again. `change` updates the notes already showing, so a save or delete is visible at once. */
  function refresh(change = (notes: NoteSummary[]) => notes) {
    setList(current => current.state === "ready"
      ? { state: "ready", value: change(current.value) }
      : { state: "loading" });
    setRevision(value => value + 1);
  }

  useEffect(() => {
    const controller = new AbortController();

    listNotes(page, controller.signal).then(notes => {
      if (controller.signal.aborted) return;
      // Deleting the last note on a page leaves it empty, so step back to the one before.
      if (!notes.length && page > 0) setPage(page - 1);
      else setList({ state: "ready", value: notes });
    }).catch(error => {
      if (controller.signal.aborted) return;
      if (isSignedOut(error) && !guard.isDirty()) {
        void navigate(signInPath(window.location.pathname), { replace: true });
      } else {
        setList({ state: "failed", error });
      }
    });

    return () => controller.abort();
  }, [guard, navigate, page, revision, setPage]);

  return { list, page, setPage, refresh };
}
