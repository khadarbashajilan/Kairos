/** The Routines landmark. */
import { BoxGeometry, ConeGeometry, CylinderGeometry, Group, Mesh, MeshBasicMaterial } from "three";
import { palette } from "../palette";
import { piece, type WorldPart } from "../parts";

/** One sail, turned to its place around the hub. */
function sail(angle: number) {
  const object = new Group();
  object.add(
    piece(new BoxGeometry(0.025, 0.58, 0.02), palette.wood, [0, 0.3, 0]),
    piece(new BoxGeometry(0.13, 0.42, 0.012), palette.paper, [0.075, 0.36, 0]),
  );
  object.rotation.z = angle;
  return object;
}

/** Create a windmill whose sails keep coming round. */
export function createRoutineWindmill(): WorldPart {
  const sails = new Group();
  sails.position.set(0, 0.86, 0.29);
  sails.add(piece(new CylinderGeometry(0.045, 0.045, 0.1, 8), palette.coral, [0, 0, 0], [Math.PI / 2, 0, 0]),
    ...[0, 1, 2, 3].map(quarter => sail((quarter * Math.PI) / 2)));
  const window = new Mesh(new BoxGeometry(0.1, 0.12, 0.04), new MeshBasicMaterial({ color: palette.lamp }));
  window.position.set(0, 0.5, 0.255);
  const object = new Group();
  object.add(
    piece(new CylinderGeometry(0.21, 0.33, 0.92, 8), palette.cream, [0, 0.42, 0], [0, Math.PI / 8, 0]),
    piece(new ConeGeometry(0.28, 0.28, 8), palette.coral, [0, 1.02, 0], [0, Math.PI / 8, 0]),
    piece(new BoxGeometry(0.14, 0.25, 0.05), palette.wood, [0, 0.12, 0.3]),
    window, sails,
  );
  return {
    object,
    update(seconds) {
      sails.rotation.z = -seconds * 0.8;
    },
  };
}
