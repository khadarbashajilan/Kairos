/** Top bar shared by every page, so the logo stays put when moving between them. */
import type { ReactNode } from "react";
import { Brand } from "./Brand";
import "./page-header.css";

/** The logo, with the page's own actions on the right. */
export function PageHeader({ children }: { children?: ReactNode }) {
  return (
    <header className="page-header">
      <Brand />
      {children}
    </header>
  );
}
