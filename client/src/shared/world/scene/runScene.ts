/** Draws a scene. Shared by everything in this folder that appears on a page. */
import { type Object3D, PCFShadowMap, Scene, WebGLRenderer } from "three";
import type { LandmarkId } from "../landmarkIds";
import type { SceneElements, SceneHandle } from "../useScene";
import { createDaylight } from "./daylight";
import { disposeTree } from "./dispose";
import { createViewport, type Framing } from "./viewport";

/** Longest step, in seconds, so the scene does not jump after the browser tab was hidden. */
const longestStep = 0.05;
/** Time allowed for the light to finish changing, in milliseconds. */
const lightChangeTime = 2000;

type RunOptions = SceneElements & {
  /** Everything to draw, apart from the lights. */
  objects: Object3D[];
  framing: Framing;
  /** The landmark whose light to start with. */
  light: LandmarkId;
  paused: boolean;
  /** Change the light at once instead of fading. */
  reducedMotion: boolean;
  /**
   * Move the objects before each frame. `seconds` is the time since the last frame, and `clock` is the
   * total time spent unpaused. Return true while something still has to finish moving.
   */
  advance: (seconds: number, clock: number) => boolean;
};

type RunningScene = SceneHandle & {
  /** Draw a frame soon. Call it after changing something `advance` will act on. */
  requestDraw: () => void;
  /** Fade to a landmark's light. */
  setLight: (id: LandmarkId) => void;
};

/** Create a renderer with a transparent background, so the CSS sky shows through. */
function createRenderer(canvas: HTMLCanvasElement) {
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  return renderer;
}

/**
 * Start drawing. Throws if WebGL is unavailable.
 * While paused, frames are drawn only until the last movement or light change has finished.
 */
export function runScene(options: RunOptions): RunningScene {
  const { canvas, stage, objects, framing, light, reducedMotion, advance } = options;
  let { paused } = options;

  const renderer = createRenderer(canvas);
  const daylight = createDaylight(light);
  const scene = new Scene();
  scene.add(daylight.object, ...objects);

  let clock = 0;
  let pendingFrame = 0;
  let previousTime = 0;
  let lightSettlesAt = 0;

  /** Draw one frame, then ask for another if anything is still moving. */
  function draw(now: number) {
    pendingFrame = 0;
    const seconds = previousTime ? Math.min((now - previousTime) / 1000, longestStep) : 1 / 60;
    previousTime = now;

    if (!paused) clock += seconds;
    const moving = advance(seconds, clock);
    daylight.advance(reducedMotion ? Infinity : seconds);
    renderer.render(scene, viewport.camera);

    if (!paused || moving || now < lightSettlesAt) requestDraw();
    else previousTime = 0;
  }

  /** Schedule a frame unless one is already waiting. */
  function requestDraw() {
    if (!pendingFrame) pendingFrame = requestAnimationFrame(draw);
  }

  const viewport = createViewport({ renderer, stage, framing, onChange: requestDraw });
  canvas.addEventListener("webglcontextrestored", requestDraw);

  return {
    requestDraw,
    setLight(id) {
      daylight.setMood(id);
      lightSettlesAt = performance.now() + lightChangeTime;
      requestDraw();
    },
    setPaused(value) {
      paused = value;
      requestDraw();
    },
    dispose() {
      cancelAnimationFrame(pendingFrame);
      viewport.dispose();
      canvas.removeEventListener("webglcontextrestored", requestDraw);
      disposeTree(scene);
      renderer.dispose();
    },
  };
}
