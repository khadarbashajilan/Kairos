/** Motion preferences set in the visitor's operating system. */

/** Whether the visitor has asked for less animation. */
export function prefersReducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
