/** The stages of loading something. Only a finished load has a value, and only a failed one has an error. */
export type LoadState<T> =
  | { state: "loading" }
  | { state: "ready"; value: T }
  | { state: "failed"; error: unknown };
