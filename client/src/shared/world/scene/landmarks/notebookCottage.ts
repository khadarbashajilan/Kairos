/** The Notes landmark. */
import {
  BoxGeometry, ConeGeometry, CylinderGeometry, ExtrudeGeometry, Group, IcosahedronGeometry, Mesh,
  MeshBasicMaterial, Shape, Vector2,
} from "three";
import { palette } from "../palette";
import { piece, type WorldPart } from "../parts";

/** Slope of the roof in radians. */
const roofPitch = 0.62;

/** Half of the open book that forms the roof: a cover with a block of pages beneath it. */
function bookHalf(side: 1 | -1) {
  const half = new Group();
  half.add(
    piece(new BoxGeometry(0.56, 0.035, 0.84), palette.coral, [side * 0.28, 0, 0]),
    piece(new BoxGeometry(0.51, 0.11, 0.77), palette.paper, [side * 0.255, -0.0725, 0]),
  );
  half.position.y = 0.84;
  half.rotation.z = -side * roofPitch;
  return half;
}

/** Walls and gables in one block, cut to sit just under the pages. */
function walls() {
  const outline = new Shape([[-0.33, -0.04], [0.33, -0.04], [0.33, 0.44], [0, 0.67], [-0.33, 0.44]]
    .map(([x, y]) => new Vector2(x, y)));
  return piece(new ExtrudeGeometry(outline, { depth: 0.6, bevelEnabled: false }).translate(0, 0, -0.3), palette.cream);
}

/** A sharpened pencil standing on its end. */
function pencil() {
  const object = new Group();
  object.add(
    piece(new CylinderGeometry(0.055, 0.055, 0.72, 6), palette.pencil, [0, 0.36, 0]),
    piece(new ConeGeometry(0.055, 0.14, 6), palette.sand, [0, 0.79, 0]),
    piece(new ConeGeometry(0.022, 0.056, 6), palette.graphite, [0, 0.835, 0]),
  );
  return object;
}

/** A window that glows whatever the light outside. */
function litWindow(x: number) {
  const pane = new Mesh(new BoxGeometry(0.13, 0.14, 0.02), new MeshBasicMaterial({ color: palette.lamp }));
  pane.position.set(x, 0.29, 0.305);
  return pane;
}

/** One ball of chimney smoke. */
function smokePuff() {
  const puff = piece(new IcosahedronGeometry(0.06, 1), palette.snow);
  puff.castShadow = false;
  return puff;
}

/** Create a cottage with an open book for a roof, a smoking chimney and a pencil beside it. */
export function createNotebookCottage(): WorldPart {
  const object = new Group();
  const smoke = [0, 1, 2].map(smokePuff);
  const writing = pencil();
  writing.position.set(0.56, -0.03, 0.2);
  writing.rotation.z = -0.13;
  object.add(
    walls(),
    piece(new BoxGeometry(0.13, 0.27, 0.03), palette.wood, [0, 0.13, 0.305]),
    piece(new BoxGeometry(0.11, 0.3, 0.11), palette.brick, [0.24, 0.84, -0.18]),
    bookHalf(1), bookHalf(-1), writing, litWindow(-0.18), litWindow(0.18), ...smoke,
  );
  return {
    object,
    update(seconds) {
      smoke.forEach((puff, index) => {
        // Each puff rises, swells and shrinks again. `life` runs from 0 to 1, then repeats.
        const life = (seconds * 0.22 + index / smoke.length) % 1;
        puff.position.set(0.24 + Math.sin(life * 5) * 0.04, 1.02 + life * 0.45, -0.18);
        puff.scale.setScalar(Math.sin(life * Math.PI) * 1.1 + 0.001);
      });
    },
  };
}
