/** The elements every 3D scene is drawn in. Used by the stage components, inside a `WorldSky`. */
import type { RefObject } from "react";
import { MotionToggle } from "./MotionToggle";

type SceneFrameProps = {
  canvasRef: RefObject<HTMLCanvasElement | null>;
  stageRef: RefObject<HTMLDivElement | null>;
  status: "loading" | "ready" | "unavailable";
  paused: boolean;
  onPausedChange: (paused: boolean) => void;
  className?: string;
};

/** Canvas, stage and pause button. Without WebGL it stays empty, leaving only the sky behind it. */
export function SceneFrame({
  canvasRef, stageRef, status, paused, onPausedChange, className = "",
}: SceneFrameProps) {
  return (
    <>
      {/* Drawn across the whole sky so clouds and stars are never cut off at the stage's edge. */}
      <canvas ref={canvasRef} className="world-canvas" data-status={status} aria-hidden="true" />
      <div ref={stageRef} className={`world-stage ${className}`}>
        {status === "ready" && <MotionToggle paused={paused} onToggle={() => onPausedChange(!paused)} />}
      </div>
    </>
  );
}
