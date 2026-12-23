/** The Kairos logo. */
import { Link } from "react-router";

/**
 * An open ring completed by a dot, drawn in the surrounding text colour.
 * The favicon in public/favicon.svg uses the same shapes, so change both together.
 */
function BrandMark() {
  return (
    <svg className="brand-mark" viewBox="0 0 32 32" aria-hidden="true">
      <path d="M27.25 13.61A11.5 11.5 0 1 1 18.39 4.75" fill="none" stroke="currentColor" strokeWidth="5" />
      <circle cx="24.13" cy="7.87" r="3.5" fill="currentColor" />
    </svg>
  );
}

/** Logo and name, linked to the landing page. */
export function Brand() {
  return (
    <Link to="/" className="brand" aria-label="Kairos home">
      <BrandMark />
      Kairos
    </Link>
  );
}
