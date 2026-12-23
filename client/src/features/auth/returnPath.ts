/** Remembers which page to return to after signing in, through `?from=` on the sign-in page. */

/** The sign-in page's URL, set to return to `from` afterwards. */
export function signInPath(from: string) {
  return `/login?from=${encodeURIComponent(from)}`;
}

/** Where to go after signing in. Only Notes paths are allowed, so a crafted link cannot redirect elsewhere. */
export function destinationFrom(search: string) {
  const from = new URLSearchParams(search).get("from") ?? "";
  return /^\/notes(?:\/[a-zA-Z0-9-]+)?$/.test(from) ? from : "/notes";
}
