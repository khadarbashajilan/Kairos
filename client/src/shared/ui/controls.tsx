/**
 * Buttons and form fields used across the app.
 * Adapted from the Obsidian UI button, input and textarea. Their styles are in styles/controls.css.
 */
import type { ComponentProps } from "react";
import { Link } from "react-router";

/**
 * `primary` is the main action, used at most once per view. `secondary` is every other action.
 * `destructive` is a secondary button for deleting things.
 */
type Variant = "primary" | "secondary" | "destructive";

type ButtonProps = ComponentProps<"button"> & { variant?: Variant };

/** A button that does not submit its form unless `type="submit"` is set. */
export function Button({ variant = "primary", type = "button", ...props }: ButtonProps) {
  return <button data-slot="button" data-variant={variant} type={type} {...props} />;
}

type ButtonLinkProps = Omit<ComponentProps<typeof Link>, "className"> & { variant?: Variant };

/** A link that looks like a button. Use it to go somewhere, and `Button` to do something. */
export function ButtonLink({ variant = "primary", ...props }: ButtonLinkProps) {
  return <Link className="action" data-variant={variant} {...props} />;
}

/** Single-line text field. */
export function Input(props: ComponentProps<"input">) {
  return <input data-slot="input" {...props} />;
}

/** Multi-line text field. */
export function Textarea(props: ComponentProps<"textarea">) {
  return <textarea data-slot="textarea" {...props} />;
}
