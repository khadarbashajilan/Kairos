/** Clouds and stars. */
import { BufferGeometry, Float32BufferAttribute, Group, IcosahedronGeometry, Points, PointsMaterial } from "three";
import { palette } from "./palette";
import { piece, standOnSphere, type WorldPart } from "./parts";
import { createRandom } from "./random";

/** Distance of the clouds from the centre of the planet. */
const cloudRadius = 2.72;
/** `tilt` is the angle down from the north pole and `turn` the angle around it, in radians. */
const cloudSpots = [
  { tilt: 1.15, turn: 0.7, size: 1 }, { tilt: 0.85, turn: 2.2, size: 0.8 },
  { tilt: 1.45, turn: 3.3, size: 1.15 }, { tilt: 1.05, turn: 4.6, size: 0.9 }, { tilt: 1.6, turn: 5.6, size: 0.8 },
];

/** Create one cloud from three puffs. A `size` of 1 is about half a world unit wide. */
function createCloud(size: number) {
  const puff = new IcosahedronGeometry(0.17, 1);
  const middle = piece(puff, palette.snow);
  const left = piece(puff, palette.snow, [-0.17, -0.03, 0.02]);
  const right = piece(puff, palette.snow, [0.18, -0.02, 0]);
  left.scale.setScalar(0.72);
  right.scale.setScalar(0.8);
  const cloud = new Group();
  cloud.add(middle, left, right);
  cloud.scale.set(size, size * 0.72, size);
  return cloud;
}

/** Create a slowly turning ring of clouds around the planet. */
export function createClouds(): WorldPart {
  const object = new Group();
  for (const { tilt, turn, size } of cloudSpots) {
    const cloud = createCloud(size);
    standOnSphere(cloud, tilt, turn, cloudRadius);
    object.add(cloud);
  }
  return { object, update: seconds => { object.rotation.y = seconds * 0.035; } };
}

/** Create a still field of stars far behind the scene. */
export function createStars(): WorldPart {
  const random = createRandom(3);
  const positions = Array.from({ length: 220 }, () =>
    [(random() - 0.5) * 70, (random() - 0.35) * 40, -18 - random() * 6]).flat();
  const geometry = new BufferGeometry().setAttribute("position", new Float32BufferAttribute(positions, 3));
  const material = new PointsMaterial({
    color: 0xffffff, size: 2, sizeAttenuation: false, transparent: true, opacity: 0.55,
  });
  return { object: new Points(geometry, material) };
}
