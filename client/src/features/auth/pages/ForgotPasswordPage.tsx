/** Page for requesting a password reset email. */
import { useState } from "react";
import { useDocumentTitle } from "../../../shared/hooks/useDocumentTitle";
import { ButtonLink } from "../../../shared/ui/controls";
import { auth } from "../api";
import { AuthCard } from "../AuthCard";
import { AuthForm, EmailField } from "../AuthForm";
import { useAuthForm } from "../useAuthForm";

/** Requests a reset link. The confirmation never reveals whether the account exists. */
export function ForgotPasswordPage() {
  useDocumentTitle("Forgot password?");
  const [sent, setSent] = useState(false);
  const form = useAuthForm(async ({ email }) => {
    await auth.forgot(email);
    setSent(true);
  });

  return (
    <AuthCard heading={sent ? "Check your inbox" : "Forgot password?"}
      links={<ButtonLink variant="secondary" to="/login">Back to sign in</ButtonLink>}>
      {sent ? (
        <p role="status">If an account uses that email, a reset link will arrive shortly. Check your spam folder too.</p>
      ) : (
        <AuthForm form={form} submitLabel="Send reset link">
          <p>Enter the email you use for Kairos.</p>
          <EmailField error={form.fieldErrors.email} />
        </AuthForm>
      )}
    </AuthCard>
  );
}
