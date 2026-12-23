/** Page opened from a password reset email. */
import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { useDocumentTitle } from "../../../shared/hooks/useDocumentTitle";
import { ButtonLink } from "../../../shared/ui/controls";
import { auth } from "../api";
import { AuthCard } from "../AuthCard";
import { AuthForm, NewPasswordField } from "../AuthForm";
import { useAuthForm } from "../useAuthForm";
import { useSession } from "../useSession";

const tokenFormat = /^[a-f0-9]{96}$/;

/**
 * Take the reset token from the URL's `#token=` and remove it from the address bar,
 * so it does not stay in the browser history or get shared by accident.
 */
function useResetToken() {
  const [token] = useState(() => new URLSearchParams(window.location.hash.slice(1)).get("token") ?? "");
  useEffect(() => {
    if (!window.location.hash) return;
    const { pathname, search } = window.location;
    window.history.replaceState(window.history.state, "", pathname + search);
  }, []);
  return token;
}

/** Sets a new password, then sends the user to sign in. Asks for a new link if the token looks wrong. */
export function ResetPasswordPage() {
  useDocumentTitle("Set a new password");
  const navigate = useNavigate();
  const token = useResetToken();
  const { endSession } = useSession();
  const form = useAuthForm(async ({ password }) => {
    await auth.reset(token, password);
    // The server signs the account out everywhere when its password changes.
    endSession();
    await navigate("/login", { replace: true, state: { notice: "Password updated. Sign in again." } });
  });

  return (
    <AuthCard heading="Set a new password" links={<>
      <ButtonLink variant="secondary" to="/login">Back to sign in</ButtonLink>
      <ButtonLink variant="secondary" to="/forgot-password">Request a fresh link</ButtonLink>
    </>}>
      {tokenFormat.test(token) ? (
        <AuthForm form={form} submitLabel="Save new password">
          <NewPasswordField error={form.fieldErrors.password} />
        </AuthForm>
      ) : (
        <p role="alert">Open the link from your reset email, or request a new one.</p>
      )}
    </AuthCard>
  );
}
