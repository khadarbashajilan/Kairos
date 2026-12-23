/** Protects unsaved work when the user tries to leave. */
import { useEffect, useMemo, useRef } from "react";
import { useBlocker } from "react-router";

export type LeaveGuard = {
  /** Record whether there are unsaved changes. */
  setDirty: (dirty: boolean) => void;
  isDirty: () => boolean;
  /** Record whether a save, delete or sign-out is in progress. */
  setBusy: (busy: boolean) => void;
  isBusy: () => boolean;
};

/**
 * Block navigation while a request is in progress, and ask before discarding unsaved changes.
 * The state lives in a ref because the router and browser read it at the moment of leaving,
 * before a render could deliver it. The returned guard never changes.
 */
export function useLeaveGuard(): LeaveGuard {
  const state = useRef({ dirty: false, busy: false });

  useBlocker(() => {
    const { dirty, busy } = state.current;
    return busy || (dirty && !window.confirm("Discard unsaved changes?"));
  });

  useEffect(() => {
    function warnBeforeUnload(event: BeforeUnloadEvent) {
      if (state.current.dirty || state.current.busy) event.preventDefault();
    }
    window.addEventListener("beforeunload", warnBeforeUnload);
    return () => window.removeEventListener("beforeunload", warnBeforeUnload);
  }, []);

  return useMemo(() => ({
    setDirty(dirty) { state.current.dirty = dirty; },
    isDirty: () => state.current.dirty,
    setBusy(busy) { state.current.busy = busy; },
    isBusy: () => state.current.busy,
  }), []);
}
