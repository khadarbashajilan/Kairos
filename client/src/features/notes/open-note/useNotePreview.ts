/** Starts loading a note when its link is hovered or focused, so it opens faster. */
import { useCallback, useEffect, useRef } from "react";
import { openNote } from "../api";

/** How long, in milliseconds, an unused preview is kept. */
const previewLifetime = 5000;

/** A note request that can be cancelled through its controller. */
type NoteRead = { id: string; controller: AbortController; result: ReturnType<typeof openNote> };

/** Begin reading a note. */
function startRead(id: string): NoteRead {
  const controller = new AbortController();
  return { id, controller, result: openNote(id, controller.signal) };
}

/**
 * Keep at most one early read, for the note the user is most likely to open next.
 * It is dropped when it expires, when it fails, or when the tab is hidden.
 */
export function useNotePreview() {
  const preview = useRef<NoteRead | null>(null);
  const expiry = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  /** Cancel and forget the current preview. */
  const discard = useCallback(() => {
    clearTimeout(expiry.current);
    preview.current?.controller.abort();
    preview.current = null;
  }, []);

  useEffect(() => {
    function discardWhenHidden() {
      if (document.hidden) discard();
    }
    document.addEventListener("visibilitychange", discardWhenHidden);
    return () => {
      document.removeEventListener("visibilitychange", discardWhenHidden);
      discard();
    };
  }, [discard]);

  /** Start reading a note that may be opened next. */
  function prepare(id: string) {
    if (preview.current?.id === id) return;
    discard();
    const read = startRead(id);
    preview.current = read;
    expiry.current = setTimeout(discard, previewLifetime);
    read.result.catch(() => {
      if (preview.current === read) discard();
    });
  }

  /** Read a note that is being opened, reusing its preview. The caller becomes responsible for cancelling it. */
  const select = useCallback((id: string) => {
    if (preview.current?.id !== id) {
      discard();
      return startRead(id);
    }
    const read = preview.current;
    clearTimeout(expiry.current);
    preview.current = null;
    return read;
  }, [discard]);

  return { prepare, select, discard };
}

export type NotePreview = ReturnType<typeof useNotePreview>;
