/** Sign-in page. */
import { useState } from "react";
import { Navigate, useLocation } from "react-router";
import { ApiError } from "../../../shared/api/http";
import { useDocumentTitle } from "../../../shared/hooks/useDocumentTitle";
import { Button, ButtonLink } from "../../../shared/ui/controls";
import { auth } from "../api";
import { AuthCard } from "../AuthCard";
import { AuthForm, CurrentPasswordField, EmailField } from "../AuthForm";
import { destinationFrom } from "../returnPath";
import { useAuthForm } from "../useAuthForm";
import { useSession } from "../useSession";
import { VerifyEmailStep } from "../VerifyEmailStep";

/** Signs in. Anyone who is signed in moves on to the note in `?from=`, or to the notes list. */
export function LoginPage() {
  useDocumentTitle("Sign in");
  const { session, startSession } = useSession();
  const { search, state } = useLocation();
  const [unverified, setUnverified] = useState<{ email: string; password: string }>();
  const form = useAuthForm(async ({ email, password }) => {
    try {
      startSession(await auth.login(email, password));
    } catch (error) {
      if (!(error instanceof ApiError && error.message === "Verify your email to sign in.")) throw error;
      setUnverified({ email, password });
    }
  });

  if (session.status === "signedIn") return <Navigate to={destinationFrom(search)} replace />;

  if (unverified) {
    return (
      <AuthCard heading="Verify your email" links={
        <Button variant="secondary" onClick={() => setUnverified(undefined)}>Back to sign in</Button>
      }>
        <VerifyEmailStep credentials={unverified}
          onVerified={async () => startSession(await auth.login(unverified.email, unverified.password))} />
      </AuthCard>
    );
  }

  return (
    <AuthCard heading="Sign in" links={<>
      <ButtonLink variant="secondary" to="/forgot-password">Forgot password?</ButtonLink>
      <ButtonLink variant="secondary" to="/register">Create an account</ButtonLink>
    </>}>
      <AuthForm form={form} submitLabel="Sign in">
        {/* Set by the register and reset pages when they send the user here. */}
        {state?.notice && <p role="status">{state.notice}</p>}
        <EmailField error={form.fieldErrors.email} />
        <CurrentPasswordField error={form.fieldErrors.password} />
      </AuthForm>
    </AuthCard>
  );
}
