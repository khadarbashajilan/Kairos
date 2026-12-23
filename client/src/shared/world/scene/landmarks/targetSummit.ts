/** The Targets landmark. */
import {
  BufferGeometry, ConeGeometry, CylinderGeometry, DoubleSide, Float32BufferAttribute, Group, Mesh, MeshStandardMaterial,
} from "three";
import { palette } from "../palette";
import { piece, type WorldPart } from "../parts";

const ringColors = [palette.coral, palette.paper, palette.coral, palette.paper, palette.coral];

/** An archery target on two legs. Each ring is smaller than the last and sits slightly in front. */
function bullseye() {
  const object = new Group();
  ringColors.forEach((color, ring) => {
    const radius = 0.21 - ring * 0.042;
    object.add(piece(new CylinderGeometry(radius, radius, 0.04, 28), color, [0, 0.27, ring * 0.008], [Math.PI / 2, 0, 0]));
  });
  object.add(...[-1, 1].map(side =>
    piece(new CylinderGeometry(0.014, 0.014, 0.34, 5), palette.wood, [side * 0.12, 0.1, -0.04], [0.15, 0, side * 0.2])));
  return object;
}

/** A triangular flag, hinged along its left edge so it can flutter. */
function pennant() {
  const corners = [[0, 0.11, 0], [0, -0.11, 0], [0.32, 0, 0]].flat();
  const geometry = new BufferGeometry().setAttribute("position", new Float32BufferAttribute(corners, 3));
  geometry.computeVertexNormals();
  return new Mesh(geometry, new MeshStandardMaterial({ color: palette.coral, side: DoubleSide, flatShading: true }));
}

/** Create a snowy peak with a flag on top and a bullseye at its foot. */
export function createTargetSummit(): WorldPart {
  const flag = pennant();
  flag.position.y = 1.35;
  const target = bullseye();
  target.position.set(0.3, 0, 0.42);
  target.rotation.set(-0.2, 0.15, 0);
  const object = new Group();
  object.add(
    piece(new ConeGeometry(0.5, 1.05, 7), palette.rock, [-0.08, 0.47, -0.1]),
    piece(new ConeGeometry(0.195, 0.41, 7), palette.snow, [-0.08, 0.81, -0.1]),
    piece(new ConeGeometry(0.3, 0.55, 6), palette.rock, [0.34, 0.22, -0.2], [0, 0.5, 0]),
    piece(new ConeGeometry(0.24, 0.42, 6), palette.rock, [-0.46, 0.16, 0.08], [0, 0.9, 0]),
    target,
  );
  const mast = new Group();
  mast.position.set(-0.08, 0, -0.1);
  mast.add(piece(new CylinderGeometry(0.013, 0.013, 0.52, 6), palette.wood, [0, 1.22, 0]), flag);
  object.add(mast);
  return {
    object,
    update(seconds) {
      flag.rotation.y = Math.sin(seconds * 2.2) * 0.28;
    },
  };
}
