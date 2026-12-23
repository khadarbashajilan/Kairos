/** Trees scattered over dry land. */
import {
  type BufferGeometry, Color, ConeGeometry, CylinderGeometry, Group, IcosahedronGeometry, InstancedMesh,
  MeshStandardMaterial, Object3D, Vector3,
} from "three";
import { palette } from "./palette";
import { standOnSphere, type WorldPart } from "./parts";
import { createRandom } from "./random";
import { seaRadius, type Terrain } from "./terrain";

const treeCount = 150;
/** Limits the search for free spots so it always ends. */
const maxAttempts = 4000;
/** Lowest ground a tree grows on, which keeps them off the beaches. */
const treeLine = 0.035;
/** Space kept around each landmark, as an angle in radians. */
const clearingAngle = 0.4;

/** Draw one shape at many spots in a single call. `tints` optionally colours each copy. */
function instances(geometry: BufferGeometry, color: number, spots: Object3D[], tints?: number[]) {
  const material = new MeshStandardMaterial({ color, roughness: 0.85, flatShading: true });
  const mesh = new InstancedMesh(geometry, material, spots.length);
  const tint = new Color();
  spots.forEach((spot, index) => {
    mesh.setMatrixAt(index, spot.matrix);
    if (tints) mesh.setColorAt(index, tint.setHex(tints[index]));
  });
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

/** Scatter trees over dry land, leaving clearings around the given landmark directions. */
export function createForest({ heightAt }: Terrain, clearings: Vector3[]): WorldPart {
  const random = createRandom(5);
  const pines: Object3D[] = [];
  const rounds: Object3D[] = [];
  const direction = new Vector3();
  for (let attempt = 0; attempt < maxAttempts && pines.length + rounds.length < treeCount; attempt++) {
    const tilt = Math.acos(1 - 2 * random());
    const turn = random() * Math.PI * 2;
    direction.setFromSphericalCoords(1, tilt, turn);
    const height = heightAt(direction);
    if (height < treeLine || clearings.some(clearing => clearing.angleTo(direction) < clearingAngle)) continue;
    const spot = new Object3D();
    standOnSphere(spot, tilt, turn, seaRadius + height - 0.02);
    spot.scale.setScalar(0.65 + random() * 0.6);
    spot.updateMatrix();
    (random() < 0.6 ? pines : rounds).push(spot);
  }
  const trunk = new CylinderGeometry(0.018, 0.026, 0.12, 5).translate(0, 0.05, 0);
  const object = new Group();
  object.add(
    instances(trunk, palette.trunk, [...pines, ...rounds]),
    instances(new ConeGeometry(0.1, 0.2, 7).translate(0, 0.18, 0), palette.pine, pines),
    instances(new ConeGeometry(0.075, 0.17, 7).translate(0, 0.28, 0), palette.pine, pines),
    instances(new IcosahedronGeometry(0.1, 1).translate(0, 0.19, 0), 0xffffff, rounds,
      rounds.map(() => random() < 0.3 ? palette.blossom : palette.leaf)),
  );
  return { object };
}
