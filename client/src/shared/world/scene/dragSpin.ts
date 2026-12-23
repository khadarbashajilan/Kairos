/** Turns pointer drags on an element into rotation. */

const radiansPerPixel = 0.008;
/** How far ahead, in seconds, a flick carries the planet. */
const flickSeconds = 0.22;
/** Holding still for longer than this, in milliseconds, cancels the flick. */
const flickTimeout = 80;
const shortestInterval = 0.008;

type SpinHandlers = {
  /** Called for each movement with the angle to turn by. */
  onTurn: (radians: number) => void;
  /** Called when the drag ends with the extra angle its speed is worth. */
  onRelease: (flick: number) => void;
};

/** Listen for horizontal drags. Returns a function that stops listening. */
export function listenForSpin(element: HTMLElement, { onTurn, onRelease }: SpinHandlers) {
  const listeners = new AbortController();
  const { signal } = listeners;
  let last: { x: number; time: number } | null = null;
  let speed = 0;

  function start(event: PointerEvent) {
    const onControl = event.target instanceof Element && event.target.closest("button");
    if (event.button !== 0 || onControl) return;
    element.setPointerCapture(event.pointerId);
    last = { x: event.clientX, time: event.timeStamp };
    speed = 0;
  }

  function move(event: PointerEvent) {
    if (!last) return;
    const radians = (event.clientX - last.x) * radiansPerPixel;
    speed = radians / Math.max(shortestInterval, (event.timeStamp - last.time) / 1000);
    last = { x: event.clientX, time: event.timeStamp };
    onTurn(radians);
  }

  function end(event: PointerEvent) {
    if (!last) return;
    const heldStill = event.timeStamp - last.time > flickTimeout;
    last = null;
    onRelease(heldStill ? 0 : speed * flickSeconds);
  }

  element.addEventListener("pointerdown", start, { signal });
  element.addEventListener("pointermove", move, { signal });
  element.addEventListener("pointerup", end, { signal });
  element.addEventListener("pointercancel", end, { signal });
  return () => listeners.abort();
}
