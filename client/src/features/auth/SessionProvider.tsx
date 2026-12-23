/** Global session state: who is signed in, for every page. */
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { isSignedOut, onSessionLost } from "../../shared/api/http";
import { auth, type Account } from "./api";
import { SessionContext, type Session } from "./useSession";

/**
 * Ask the server who is signed in and share the answer with the whole app.
 * The session cookie is hidden from JavaScript, so the server is the only reliable source.
 * It is asked on load and whenever the user returns to the tab, which picks up changes made in other tabs.
 */
export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session>({ status: "checking" });
  /** Counts session changes, so a slow check cannot overwrite a newer sign-in or sign-out. */
  const changes = useRef(0);

  /** Record a change that is already known to be true. */
  const change = useCallback((next: Session) => {
    changes.current += 1;
    setSession(next);
  }, []);

  const check = useCallback(async () => {
    changes.current += 1;
    const started = changes.current;
    let answer: (previous: Session) => Session;
    try {
      const account = await auth.me();
      answer = () => ({ status: "signedIn", account });
    } catch (error) {
      answer = previous => {
        const wasSignedIn = previous.status === "signedIn" || previous.status === "ended";
        if (isSignedOut(error)) return { status: wasSignedIn ? "ended" : "signedOut" };
        // A failed connection says nothing about the session, so keep what was known.
        return previous.status === "checking" ? { status: "failed", error } : previous;
      };
    }
    if (started === changes.current) setSession(answer);
  }, []);

  useEffect(() => {
    void check();
    function checkWhenVisible() {
      if (!document.hidden) void check();
    }
    document.addEventListener("visibilitychange", checkWhenVisible);
    return () => document.removeEventListener("visibilitychange", checkWhenVisible);
  }, [check]);

  // Any refused request means the session has expired or was revoked.
  useEffect(() => onSessionLost(() => change({ status: "ended" })), [change]);

  const value = useMemo(() => ({
    session,
    startSession: (account: Account) => change({ status: "signedIn", account }),
    endSession: () => change({ status: "ended" }),
    retry: () => {
      change({ status: "checking" });
      void check();
    },
  }), [session, change, check]);

  return <SessionContext value={value}>{children}</SessionContext>;
}
