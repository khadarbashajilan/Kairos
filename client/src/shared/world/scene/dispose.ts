/** Clean-up for Three.js objects, which the browser does not free by itself. */
import { InstancedMesh, type Light, Mesh, type Object3D, Points } from "three";

/** Free the GPU resources held by everything under `root`. */
export function disposeTree(root: Object3D) {
  root.traverse(object => {
    if (object instanceof InstancedMesh) object.dispose();
    if (object instanceof Mesh || object instanceof Points) {
      object.geometry.dispose();
      for (const material of [object.material].flat()) material.dispose();
    }
    if ("isLight" in object) (object as Light).dispose();
  });
}
