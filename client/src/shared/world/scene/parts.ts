/** Shared building blocks for the models in every scene. */
import { type BufferGeometry, Mesh, MeshStandardMaterial, type Object3D, Quaternion, Vector3 } from "three";

/** Something that stands in the world. `update` receives the animation clock, which stops while paused. */
export type WorldPart = { object: Object3D; update?: (seconds: number) => void };

/** An x, y and z value. */
type Triple = [number, number, number];

/** One flat-shaded piece of a model, resting wherever `position` puts its centre. */
export function piece(geometry: BufferGeometry, color: number, position: Triple = [0, 0, 0], rotation: Triple = [0, 0, 0]) {
  const mesh = new Mesh(geometry, new MeshStandardMaterial({ color, roughness: 0.8, flatShading: true }));
  mesh.position.set(...position);
  mesh.rotation.set(...rotation);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

const yAxis = new Vector3(0, 1, 0);
const xAxis = new Vector3(1, 0, 0);

/**
 * Stand an object on a sphere. `tilt` is the angle down from the north pole and `turn` the angle
 * around it, both in radians. The object's +z side faces away from the pole.
 */
export function standOnSphere(object: Object3D, tilt: number, turn: number, radius: number) {
  object.quaternion.setFromAxisAngle(yAxis, turn).multiply(new Quaternion().setFromAxisAngle(xAxis, tilt));
  object.position.set(0, radius, 0).applyQuaternion(object.quaternion);
}
