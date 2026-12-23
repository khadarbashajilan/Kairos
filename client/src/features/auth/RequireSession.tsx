/** Route guard for pages that need an account. */
import { Navigate, Outlet, useLocation } from "react-router";
import { errorMessage } from "../../shared/api/http";
import { Button } from "../../shared/ui/controls";
import { PageHeader } from "../../shared/ui/PageHeader";
import { signInPath } from "./returnPath";
import { useSession } from "./useSession";
import "./auth.css";

/**
 * Layout route that opens its pages for signed-in users and sends everyone else to sign in.
 * This only decides what to show. The server checks the session on every request.
 */
export function RequireSession() {
  const { session, retry } = useSession();
  const { pathname } = useLocation();

  if (session.status === "signedIn" || session.status === "ended") return <Outlet />;
  if (session.status === "signedOut") {
    return <Navigate to={signInPath(pathname)} replace />;
  }
  return (
    <div className="session-check">
      <PageHeader />
      <main>
        {session.status === "checking" && <p role="status">Opening your workspace…</p>}
        {session.status === "failed" && <>
          <p role="alert">{errorMessage(session.error)}</p>
          <Button onClick={retry}>Retry</Button>
        </>}
      </main>
    </div>
  );
}
