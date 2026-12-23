/** The one place the client talks to the Kairos API. Feature `api.ts` files build on `request`. */

const genericFailure = "Could not complete the request. Please try again.";

/** A response the server refused, with a message that is safe to show. */
export class ApiError extends Error {
  /**
   * @param status HTTP status code.
   * @param message What went wrong, in words for the user.
   * @param fields Validation messages, keyed by the name of the input they belong to.
   */
  constructor(readonly status: number, message: string, readonly fields: Record<string, string> = {}) {
    super(message);
  }
}

/** Narrow an unknown value to an object whose properties can be checked. */
export function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/** Whether the server refused a request because the session is missing or has expired. */
export function isSignedOut(error: unknown) {
  return error instanceof ApiError && error.status === 401;
}

const sessionLostListeners = new Set<() => void>();

/** Run `listener` whenever a request is refused because the session is over. Returns a function that stops it. */
export function onSessionLost(listener: () => void) {
  sessionLostListeners.add(listener);
  return () => {
    sessionLostListeners.delete(listener);
  };
}

/** Turn any failure into a message to show the user. */
export function errorMessage(error: unknown) {
  if (!(error instanceof ApiError)) return genericFailure;
  if (error.status === 403 && error.message === "Untrusted request origin.") {
    return import.meta.env.DEV
      ? "Kairos could not verify this site address. Open the HTTPS address configured in the server’s AUTH_ALLOWED_ORIGIN setting, including its port."
      : "Kairos could not verify this site address. Open your usual Kairos link. If you’re already there, contact your administrator.";
  }
  return error.message;
}

/** Read a JSON body. Returns null when the body is empty or is not JSON. */
async function readBody(response: Response): Promise<unknown> {
  const text = await response.text();
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

/** Collect FastAPI validation issues by input name. */
function validationMessages(detail: unknown) {
  const fields: Record<string, string> = {};
  if (!Array.isArray(detail)) return fields;
  for (const issue of detail) {
    if (isObject(issue) && Array.isArray(issue.loc) && typeof issue.msg === "string") {
      fields[String(issue.loc.at(-1))] = issue.msg.replace(/^Value error, /, "");
    }
  }
  return fields;
}

/** Build the error for a refused request from FastAPI's `detail`, which is a message or a list of issues. */
function toApiError(status: number, body: unknown) {
  const detail = isObject(body) ? body.detail : null;
  const fields = validationMessages(detail);
  const message = typeof detail === "string"
    ? detail
    : Object.values(fields)[0] || "Request failed. Please try again.";
  return new ApiError(status, message, fields);
}

/**
 * Send a request with the session cookie and return the response body, or null if there is none.
 * The body is `unknown` because callers must check its shape before using it.
 * Throws `ApiError` when the server refuses, and the browser's own error when it cannot be reached.
 */
export async function request(path: string, options: RequestInit = {}): Promise<unknown> {
  const response = await fetch(`/api${path}`, {
    credentials: "same-origin",
    cache: "no-store",
    ...options,
    headers: options.body ? { "Content-Type": "application/json" } : undefined,
  });
  const body = await readBody(response);
  if (!response.ok) {
    // A 401 from an auth endpoint is an answer, such as a wrong password, not a lost session.
    if (response.status === 401 && !path.startsWith("/auth/")) sessionLostListeners.forEach(notify => notify());
    throw toApiError(response.status, body);
  }
  return body;
}
