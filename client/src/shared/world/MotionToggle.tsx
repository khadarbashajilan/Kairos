/** Pause and play control for a scene's animation. */

const playIcon = "M4 2l10 6-10 6z";
const pauseIcon = "M3 2h3.5v12H3zM9.5 2H13v12H9.5z";

type MotionToggleProps = { paused: boolean; onToggle: () => void };

/** Round icon button that names the action it will take. */
export function MotionToggle({ paused, onToggle }: MotionToggleProps) {
  return (
    <button
      type="button"
      className="world-motion"
      aria-label={paused ? "Play animation" : "Pause animation"}
      onClick={onToggle}
    >
      <svg viewBox="0 0 16 16" aria-hidden="true">
        <path d={paused ? playIcon : pauseIcon} />
      </svg>
    </button>
  );
}
