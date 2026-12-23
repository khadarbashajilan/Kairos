/** Account creation page. */
import { Navigate, useNavigate } from "react-router";
import { useDocumentTitle } from "../../../shared/hooks/useDocumentTitle";
import { ButtonLink } from "../../../shared/ui/controls";
import { auth } from "../api";
import { AuthCard } from "../AuthCard";
import { AuthForm, EmailField, NewPasswordField } from "../AuthForm";
import { useAuthForm } from "../useAuthForm";
import { useSession } from "../useSession";

/** Creates an account, then sends the user to sign in. Anyone already signed in goes to their notes. */
export function RegisterPage() {
  useDocumentTitle("Create an account");
  const navigate = useNavigate();
  const { session } = useSession();
  const form = useAuthForm(async ({ email, password }) => {
    await auth.register(email, password);
    const notice = "Account created. Sign in to open your workspace.";
    await navigate("/login", { replace: true, state: { notice } });
  });

  if (session.status === "signedIn") return <Navigate to="/notes" replace />;

  return (
    <AuthCard heading="Create an account"
      links={<ButtonLink variant="secondary" to="/login">Back to sign in</ButtonLink>}>
      <AuthForm form={form} submitLabel="Create an account">
        <EmailField error={form.fieldErrors.email} />
        <NewPasswordField error={form.fieldErrors.password} />
      </AuthForm>
    </AuthCard>
  );
}
