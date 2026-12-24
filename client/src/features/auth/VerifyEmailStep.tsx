/** The step that asks for the emailed code, after registering or when signing in unverified. */
import { useState } from "react";
import { errorMessage } from "../../shared/api/http";
import { Button } from "../../shared/ui/controls";
import { auth } from "./api";
import { AuthForm, CodeField } from "./AuthForm";
import { useAuthForm } from "./useAuthForm";

type VerifyEmailStepProps = {
  /** Kept in memory only. The server asks for the password with every code. */
  credentials: { email: string; password: string };
  onVerified: () => Promise<void>;
};

/** Takes the code, or sends a new one. */
export function VerifyEmailStep({ credentials: { email, password }, onVerified }: VerifyEmailStepProps) {
  const [resend, setResend] = useState({ pending: false, message: "" });
  const form = useAuthForm(async ({ code }) => {
    await auth.verify(email, password, code);
    await onVerified();
  });

  async function sendNewCode() {
    setResend({ pending: true, message: "" });
    try {
      await auth.resendCode(email, password);
      setResend({ pending: false, message: "New code sent." });
    } catch (error) {
      setResend({ pending: false, message: errorMessage(error) });
    }
  }

  return (
    <>
      <AuthForm form={form} submitLabel="Verify email">
        <p>Enter the code sent to {email}. It works for 10 minutes. Check your spam folder too.</p>
        <CodeField error={form.fieldErrors.code} />
      </AuthForm>
      <Button variant="secondary" disabled={resend.pending} onClick={sendNewCode}>Send a new code</Button>
      {resend.message && <p role="status">{resend.message}</p>}
    </>
  );
}
