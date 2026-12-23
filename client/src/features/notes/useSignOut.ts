/** Ends the session from the workspace. */
import { useState } from "react";
import { useNavigate } from "react-router";
import { errorMessage } from "../../shared/api/http";
import { auth } from "../auth/api";
import { useSession } from "../auth/useSession";
import type { LeaveGuard } from "./useLeaveGuard";

/**
 * Sign out and open the sign-in page, asking first if there are unsaved changes.
 * `onStart` runs just before the request, once the user has agreed to leave.
 */
export function useSignOut(guard: LeaveGuard, onStart: () => void) {
  const navigate = useNavigate();
  const { endSession } = useSession();
  const [signingOut, setSigningOut] = useState(false);
  const [error, setError] = useState("");

  async function signOut() {
    if (guard.isBusy() || signingOut) return;
    if (guard.isDirty() && !window.confirm("Discard unsaved changes and sign out?")) return;

    guard.setBusy(true);
    onStart();
    setSigningOut(true);
    setError("");
    try {
      await auth.logout();
      endSession();
      // Clear the guard first, or it would block this navigation.
      guard.setDirty(false);
      guard.setBusy(false);
      await navigate("/login", { replace: true });
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      guard.setBusy(false);
      setSigningOut(false);
    }
  }

  return { signOut, signingOut, error };
}
