/** Detects phones and tablets. */
import { useSyncExternalStore } from "react";

const touchQuery = "(pointer: coarse)";

function subscribe(onChange: () => void) {
  const query = window.matchMedia(touchQuery);
  query.addEventListener("change", onChange);
  return () => query.removeEventListener("change", onChange);
}

/** Whether touch is the main way of pointing, so there may be no keyboard shortcuts to rely on. */
export function useTouchScreen() {
  return useSyncExternalStore(subscribe, () => window.matchMedia(touchQuery).matches);
}
