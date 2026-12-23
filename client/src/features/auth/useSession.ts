/** Access to the global session from any component. */
import { createContext, use } from "react";
import type { Account } from "./api";

/**
 * - `checking`: waiting for the server's first answer.
 * - `signedIn`: the server confirmed this account.
 * - `signedOut`: there was no session when the app opened.
 * - `ended`: a session stopped during this visit, by signing out or expiring. Pages stay on screen, so
 *   an unsaved note is not lost.
 * - `failed`: the server could not be asked.
 */
export type Session =
  | { status: "checking" }
  | { status: "signedIn"; account: Account }
  | { status: "signedOut" }
  | { status: "ended" }
  | { status: "failed"; error: unknown };

type SessionContextValue = {
  session: Session;
  /** Record a successful sign-in. */
  startSession: (account: Account) => void;
  /** Record that the session is over. This does not tell the server. */
  endSession: () => void;
  /** Ask the server again after a failure. */
  retry: () => void;
};

/** Filled in by `SessionProvider`. */
export const SessionContext = createContext<SessionContextValue | null>(null);

/** Read the session and the functions that change it. */
export function useSession() {
  const value = use(SessionContext);
  if (!value) throw new Error("useSession must be used inside SessionProvider.");
  return value;
}
