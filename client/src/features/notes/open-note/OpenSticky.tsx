/** The large sticky note that an open note is shown on. */
import { useEffect, useEffectEvent, useRef, type ReactNode } from "react";
import { stickyTone } from "../stickyTone";
import "../sticky.css";
import "./open-note.css";

type OpenStickyProps = {
  /** Decides the colour, so it matches the note on the board. */
  id: string;
  /** Called when the user clicks away from the note. Links and buttons elsewhere keep their own meaning. */
  onClickOutside: () => void;
  onEscape: () => void;
  children: ReactNode;
};

/** Paper that can be put away by clicking beside it or pressing Escape. */
export function OpenSticky({ id, onClickOutside, onEscape, children }: OpenStickyProps) {
  const paper = useRef<HTMLElement>(null);
  const clickOutside = useEffectEvent(onClickOutside);
  const escape = useEffectEvent(onEscape);

  useEffect(() => {
    // Selecting text can start on the paper and end beside it. Only a press that starts outside counts.
    let pressedOutside = false;

    function isOutside({ target }: Event) {
      return target instanceof Element && !paper.current?.contains(target) && !target.closest("a, button");
    }
    function handlePress(event: PointerEvent) {
      pressedOutside = isOutside(event);
    }
    function handleClick(event: MouseEvent) {
      if (pressedOutside && isOutside(event)) clickOutside();
      pressedOutside = false;
    }
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape" && !event.isComposing) escape();
    }

    document.addEventListener("pointerdown", handlePress);
    document.addEventListener("click", handleClick);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("pointerdown", handlePress);
      document.removeEventListener("click", handleClick);
      document.removeEventListener("keydown", handleKey);
    };
  }, []);

  return (
    <section ref={paper} className="sticky open-note" data-tone={stickyTone(id)} aria-label="Open note">
      {children}
    </section>
  );
}
