/** The content column of an account page. */
import type { ReactNode } from "react";

type AuthCardProps = {
  heading: string;
  /** Links to the other account pages. */
  links: ReactNode;
  children: ReactNode;
};

/** Lays out a heading, the page's form or message, and links to related pages. */
export function AuthCard({ heading, links, children }: AuthCardProps) {
  return (
    <section className="auth-card">
      <h1>{heading}</h1>
      {children}
      <nav aria-label="Account options">{links}</nav>
    </section>
  );
}
