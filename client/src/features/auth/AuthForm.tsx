/** The form element and fields used by the account pages. */
import type { ReactNode } from "react";
import { errorMessage } from "../../shared/api/http";
import { Button, Input } from "../../shared/ui/controls";
import type { useAuthForm } from "./useAuthForm";

type AuthFormProps = {
  /** State from `useAuthForm`. */
  form: ReturnType<typeof useAuthForm>;
  submitLabel: string;
  /** The fields, and any text above them. */
  children: ReactNode;
};

/** Wraps the fields with an error message and a submit button that shows progress. */
export function AuthForm({ form, submitLabel, children }: AuthFormProps) {
  return (
    <form onSubmit={form.handleSubmit}>
      {children}
      {form.error != null && <p role="alert">{errorMessage(form.error)}</p>}
      <Button type="submit" disabled={form.pending}>{form.pending ? "Working…" : submitLabel}</Button>
    </form>
  );
}

type FieldProps = {
  /** Validation message from the server. */
  error?: string;
};

/** Email address input, submitted as `email`. */
export function EmailField({ error }: FieldProps) {
  return (
    <label>
      Email address
      <Input type="email" name="email" autoComplete="email" required aria-invalid={Boolean(error)} />
      {error && <small>{error}</small>}
    </label>
  );
}

/** The six digits from a verification email, submitted as `code`. */
export function CodeField({ error }: FieldProps) {
  return (
    <label>
      6-digit code
      <Input name="code" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}"
        maxLength={6} required aria-invalid={Boolean(error)} />
      {error && <small>{error}</small>}
    </label>
  );
}

/** Password input for someone who already has an account, submitted as `password`. */
export function CurrentPasswordField({ error }: FieldProps) {
  return (
    <label>
      Password
      <Input type="password" name="password" autoComplete="current-password"
        minLength={1} maxLength={128} required aria-invalid={Boolean(error)} />
      {error && <small>{error}</small>}
    </label>
  );
}

/** Input for choosing a password, with the rules shown. Submitted as `password`. */
export function NewPasswordField({ error }: FieldProps) {
  return (
    <label>
      New password
      <Input type="password" name="password" autoComplete="new-password"
        minLength={8} maxLength={128} required aria-invalid={Boolean(error)} />
      <small>8–128 characters, including a digit and a symbol.</small>
      {error && <small>{error}</small>}
    </label>
  );
}
