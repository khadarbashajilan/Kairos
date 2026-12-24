/** Submission state shared by the account forms. */
import { useState, type FormEvent } from "react";
import { ApiError } from "../../shared/api/http";

type AuthValues = { email: string; password: string; code: string };

/**
 * Run `submit` when the form is sent, ignoring repeat clicks while it is in progress.
 * If `submit` throws, the error is kept for display and the user's input stays in place.
 */
export function useAuthForm(submit: (values: AuthValues) => Promise<void>) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<unknown>();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const data = new FormData(event.currentTarget);
    setError(undefined);
    setPending(true);
    try {
      const value = (name: string) => String(data.get(name) ?? "");
      await submit({ email: value("email"), password: value("password"), code: value("code") });
    } catch (cause) {
      setError(cause);
    } finally {
      setPending(false);
    }
  }

  const fieldErrors = error instanceof ApiError ? error.fields : {};
  return { pending, error, fieldErrors, handleSubmit };
}
