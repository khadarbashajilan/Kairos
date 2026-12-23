/** Browser tab titles. */
import { useEffect } from "react";

/** Show `title` in the browser tab, followed by the app's name. */
export function useDocumentTitle(title: string) {
  useEffect(() => {
    document.title = `${title} · Kairos`;
  }, [title]);
}
