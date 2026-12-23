/** Frame shared by the account pages: the app's top bar with the page's form centred below it. */
import { Outlet } from "react-router";
import { PageHeader } from "../../shared/ui/PageHeader";
import "./auth.css";

/** Layout route. The current account page renders in the `Outlet`. */
export function AuthLayout() {
  return (
    <div className="auth-layout">
      <PageHeader />
      <main>
        <Outlet />
      </main>
    </div>
  );
}
