/** Shown for any URL the app does not know. */
import { ButtonLink } from "../shared/ui/controls";
import "./not-found.css";

/** Explains that the page is missing and links back to Notes. */
export function NotFoundPage() {
  return (
    <main className="not-found">
      <h1>Page unavailable</h1>
      <ButtonLink to="/notes">Open Notes</ButtonLink>
    </main>
  );
}
