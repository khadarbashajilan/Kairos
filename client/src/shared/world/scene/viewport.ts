/** Camera placement. Keeps a scene lined up with an element on the page. */
import { MathUtils, PerspectiveCamera, type WebGLRenderer } from "three";

export type Framing = {
  /** How many world units fit across the stage's shorter side. */
  size: number;
  /** The height, in world units, shown at the middle of the stage. */
  centerY: number;
};

/** Camera height above the point it looks at, and its distance in front of the scene. */
const cameraRise = 3.5;
const cameraDistance = 15;

type ViewportOptions = {
  renderer: WebGLRenderer;
  stage: HTMLElement;
  framing: Framing;
  /** Called when a resize means the scene must be drawn again. */
  onChange: () => void;
};

/** Create a camera that draws across the whole canvas but centres and sizes the scene to the stage. */
export function createViewport({ renderer, stage, framing, onChange }: ViewportOptions) {
  const canvas = renderer.domElement;
  const { size, centerY } = framing;
  const camera = new PerspectiveCamera(26, 1, 1, 60);
  camera.position.set(0, centerY + cameraRise, cameraDistance);
  camera.lookAt(0, centerY, 0);
  const visibleHeight = 2 * Math.hypot(cameraRise, cameraDistance) * Math.tan(MathUtils.degToRad(camera.fov / 2));

  /** Match the drawing size to the canvas, then zoom and shift the view onto the stage. */
  function fit() {
    const { clientWidth: width, clientHeight: height } = canvas;
    if (!width || !height) return;
    renderer.setSize(width, height, false);

    const page = canvas.getBoundingClientRect();
    const area = stage.getBoundingClientRect();
    const stageCenterX = area.left - page.left + area.width / 2;
    const stageCenterY = area.top - page.top + area.height / 2;
    camera.zoom = (visibleHeight * Math.min(area.width, area.height)) / (size * height);
    camera.aspect = width / height;
    camera.setViewOffset(width, height, width / 2 - stageCenterX, height / 2 - stageCenterY, width, height);
    onChange();
  }

  const observer = new ResizeObserver(fit);
  observer.observe(canvas);
  observer.observe(stage);
  fit();

  return { camera, dispose: () => observer.disconnect() };
}
