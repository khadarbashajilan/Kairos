/** The Kairos planet. Place it inside a `WorldSky`. */
import { useEffect, useRef, useState } from "react";
import { prefersReducedMotion } from "../motion";
import type { LandmarkId } from "./landmarkIds";
import { SceneFrame } from "./SceneFrame";
import { useScene } from "./useScene";

type WorldStageProps = {
  /** The landmark to turn to the front. */
  landmark: LandmarkId;
  className?: string;
  /** Called with the landmark a visitor stops at after dragging the planet. */
  onLandmarkChange: (landmark: LandmarkId) => void;
};

/** Shows the planet, centred on wherever this element is laid out. */
export function WorldStage({ landmark, className, onLandmarkChange }: WorldStageProps) {
  const [paused, setPaused] = useState(prefersReducedMotion);

  // The scene keeps one callback for its whole life, so it reads the newest one through this ref.
  const reportLandmark = useRef(onLandmarkChange);
  useEffect(() => {
    reportLandmark.current = onLandmarkChange;
  }, [onLandmarkChange]);

  const { scene, ...frame } = useScene({
    paused,
    load: () => import("./scene/createWorld"),
    create: ({ createWorld }, elements) => createWorld({
      ...elements,
      landmark,
      paused,
      reducedMotion: prefersReducedMotion(),
      onLandmarkChange: id => reportLandmark.current(id),
    }),
  });

  useEffect(() => {
    scene.current?.showLandmark(landmark);
  }, [scene, landmark]);

  return <SceneFrame {...frame} className={className} paused={paused} onPausedChange={setPaused} />;
}
