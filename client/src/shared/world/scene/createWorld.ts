/** The planet scene, shown on the landing page. */
import { Group } from "three";
import type { LandmarkId } from "../landmarkIds";
import type { SceneElements, SceneHandle } from "../useScene";
import { listenForSpin } from "./dragSpin";
import { createForest } from "./forest";
import { createLandmarks } from "./landmarks";
import { createPaperPlane } from "./paperPlane";
import { createPlanetSpin } from "./planetSpin";
import { runScene } from "./runScene";
import { createClouds, createStars } from "./sky";
import { createTerrain } from "./terrain";

/** Shows the whole planet, which has a radius of 2, with its landmarks and clouds. */
const framing = { size: 5.7, centerY: 0.42 };

type WorldOptions = SceneElements & {
  landmark: LandmarkId;
  paused: boolean;
  /** Jump between landmarks instead of spinning to them. */
  reducedMotion: boolean;
  /** Called with the landmark a drag settles on. */
  onLandmarkChange: (id: LandmarkId) => void;
};

type World = SceneHandle & {
  /** Turn to a landmark and change to its light. */
  showLandmark: (id: LandmarkId) => void;
};

/** Build everything on and around the planet. Only `planet` turns to face a landmark. */
function buildScenery() {
  const terrain = createTerrain();
  const landmarks = createLandmarks();
  const forest = createForest(terrain, landmarks.map(landmark => landmark.direction));
  const grounded = [...landmarks, forest];
  const airborne = [createClouds(), createPaperPlane(), createStars()];
  const planet = new Group();
  planet.add(terrain.mesh, ...grounded.map(part => part.object));
  return { planet, landmarks, airborne, parts: [...grounded, ...airborne] };
}

/** Create the planet and start drawing it. Throws if WebGL is unavailable. */
export function createWorld({ landmark, reducedMotion, onLandmarkChange, ...options }: WorldOptions): World {
  const { planet, landmarks, airborne, parts } = buildScenery();
  const spin = createPlanetSpin(landmarks, landmark, reducedMotion);

  const scene = runScene({
    ...options,
    objects: [planet, ...airborne.map(part => part.object)],
    framing,
    light: landmark,
    reducedMotion,
    advance(seconds, clock) {
      planet.rotation.y = spin.advance(seconds) + Math.sin(clock * 0.4) * 0.1;
      for (const part of parts) part.update?.(clock);
      return spin.isTurning();
    },
  });

  function showLandmark(id: LandmarkId) {
    spin.face(id);
    scene.setLight(id);
  }

  const stopListening = listenForSpin(options.stage, {
    onTurn(radians) {
      spin.drag(radians);
      scene.requestDraw();
    },
    onRelease(flick) {
      const id = spin.release(flick);
      showLandmark(id);
      onLandmarkChange(id);
    },
  });

  return {
    showLandmark,
    setPaused: scene.setPaused,
    dispose() {
      stopListening();
      scene.dispose();
    },
  };
}
