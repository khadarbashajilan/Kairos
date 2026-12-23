/** The paper plane that circles the planet. */
import { BufferGeometry, DoubleSide, Float32BufferAttribute, Group, Mesh, MeshStandardMaterial } from "three";
import { palette } from "./palette";
import type { WorldPart } from "./parts";

const orbitRadius = 2.95;

/** Fold the plane out of three triangles: two wings and a keel. */
function foldPlane() {
  const nose = [0.26, 0, 0], tail = [-0.2, 0, 0], keel = [-0.2, -0.1, 0];
  const left = [-0.24, 0.05, -0.18], right = [-0.24, 0.05, 0.18];
  const geometry = new BufferGeometry().setAttribute("position",
    new Float32BufferAttribute([nose, tail, left, nose, right, tail, nose, keel, tail].flat(), 3));
  geometry.computeVertexNormals();
  const material = new MeshStandardMaterial({
    color: palette.paper, side: DoubleSide, roughness: 0.7, flatShading: true,
  });
  const plane = new Mesh(geometry, material);
  plane.castShadow = true;
  return plane;
}

/** Create a plane that bobs and banks as it flies along a tilted orbit. */
export function createPaperPlane(): WorldPart {
  const plane = foldPlane();
  plane.position.z = orbitRadius;
  const orbit = new Group();
  orbit.add(plane);
  const object = new Group();
  object.rotation.set(0.38, 0, -0.3);
  object.add(orbit);
  return {
    object,
    update(seconds) {
      orbit.rotation.y = seconds * 0.3 - 0.9;
      plane.position.y = Math.sin(seconds * 1.1) * 0.12;
      plane.rotation.set(Math.sin(seconds * 0.8) * 0.25, 0, Math.cos(seconds * 1.1) * 0.12);
    },
  };
}
