/** The planet itself: its hills, seas and beaches. */
import { Color, Float32BufferAttribute, IcosahedronGeometry, MathUtils, Mesh, MeshStandardMaterial, Vector3 } from "three";
import { SimplexNoise } from "three/addons/math/SimplexNoise.js";
import { palette } from "./palette";
import { createRandom } from "./random";

export const seaRadius = 2;
/** Landmarks stand on a level plateau around the north pole. */
export const plateauHeight = 0.1;
/** The ground is fully level above the edge and blends into the hills below it. */
const plateauEdge = Math.cos(0.95);
const plateauStart = Math.cos(1.3);
/** Number of times each face of the base shape is divided. Lower it to draw fewer triangles. */
const detail = 44;

export type Terrain = {
  mesh: Mesh;
  /** Height above sea level in a unit direction from the centre. Zero or less is water. */
  heightAt: (direction: Vector3) => number;
};

/** Choose a colour by height, from deep water up to high meadow. */
function colorAt(height: number) {
  if (height < -0.05) return palette.deepSea;
  if (height < 0.004) return palette.shallows;
  if (height < 0.03) return palette.sand;
  if (height < 0.11) return palette.grass;
  return palette.meadow;
}

/** Shape a sphere with noise and colour each triangle by its height. */
export function createTerrain(): Terrain {
  const noise = new SimplexNoise({ random: createRandom(11) });

  function heightAt({ x, y, z }: Vector3) {
    const rolling = noise.noise3d(x * 1.5, y * 1.5, z * 1.5) * 0.16 + noise.noise3d(x * 4, y * 4, z * 4) * 0.05;
    return MathUtils.lerp(rolling, plateauHeight, MathUtils.smoothstep(y, plateauStart, plateauEdge));
  }

  const geometry = new IcosahedronGeometry(1, detail);
  const position = geometry.getAttribute("position");
  const colors: number[] = [];
  const corner = new Vector3();
  const color = new Color();
  for (let face = 0; face < position.count; face += 3) {
    let faceHeight = 0;
    for (let index = face; index < face + 3; index++) {
      corner.fromBufferAttribute(position, index).normalize();
      const height = heightAt(corner);
      faceHeight += height / 3;
      corner.multiplyScalar(seaRadius + Math.max(0, height));
      position.setXYZ(index, corner.x, corner.y, corner.z);
    }
    color.setHex(colorAt(faceHeight));
    for (let index = 0; index < 3; index++) colors.push(color.r, color.g, color.b);
  }
  geometry.setAttribute("color", new Float32BufferAttribute(colors, 3));
  geometry.computeVertexNormals();
  const mesh = new Mesh(geometry, new MeshStandardMaterial({ vertexColors: true, roughness: 0.75, flatShading: true }));
  mesh.receiveShadow = true;
  mesh.castShadow = true;
  return { mesh, heightAt };
}
