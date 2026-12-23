/** Starts the app. Loads the font and shared styles, then renders the current route. */
import "@fontsource-variable/geist";
import { createRoot } from "react-dom/client";
import { RouterProvider } from "react-router";
import "../styles/base.css";
import "../styles/controls.css";
import { SessionProvider } from "../features/auth/SessionProvider";
import { router } from "./routes";

createRoot(document.getElementById("root")!).render(
  <SessionProvider>
    <RouterProvider router={router} />
  </SessionProvider>,
);
