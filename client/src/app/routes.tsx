/** Every URL in the app and the page it opens. */
import { createBrowserRouter } from "react-router";
import { AuthLayout } from "../features/auth/AuthLayout";
import { ForgotPasswordPage } from "../features/auth/pages/ForgotPasswordPage";
import { LoginPage } from "../features/auth/pages/LoginPage";
import { RegisterPage } from "../features/auth/pages/RegisterPage";
import { ResetPasswordPage } from "../features/auth/pages/ResetPasswordPage";
import { RequireSession } from "../features/auth/RequireSession";
import { LandingPage } from "../features/landing/LandingPage";
import { Workspace } from "../features/notes/Workspace";
import { NotFoundPage } from "./NotFoundPage";

export const router = createBrowserRouter([
  { path: "/", element: <LandingPage /> },
  {
    element: <AuthLayout />,
    children: [
      { path: "/login", element: <LoginPage /> },
      { path: "/register", element: <RegisterPage /> },
      { path: "/forgot-password", element: <ForgotPasswordPage /> },
      { path: "/reset-password", element: <ResetPasswordPage /> },
    ],
  },
  {
    element: <RequireSession />,
    children: [{ path: "/notes/:id?", element: <Workspace /> }],
  },
  { path: "*", element: <NotFoundPage /> },
]);
