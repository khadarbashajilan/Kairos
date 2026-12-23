/** Sun and ambient light, which change with the landmark in front. */
import { Color, DirectionalLight, Group, HemisphereLight, MathUtils, Vector3 } from "three";
import type { LandmarkId } from "../landmarkIds";

type Mood = { sun: Color; intensity: number; from: Vector3; ambient: Color };

/** Dawn, midday and dusk. The matching sky colours are in world.css. */
const moods: Record<LandmarkId, Mood> = {
  notes: { sun: new Color(0xffd0a0), intensity: 3.4, from: new Vector3(-4, 5, 7.5), ambient: new Color(0xb9b8ff) },
  targets: { sun: new Color(0xfff4dc), intensity: 3.5, from: new Vector3(-3, 7, 7), ambient: new Color(0xbfe6ff) },
  routines: { sun: new Color(0xffc4a2), intensity: 3.3, from: new Vector3(4.5, 4.5, 7), ambient: new Color(0xa79cff) },
};
const changeSpeed = 3;

/** Create the sun with a shadow area that just covers the planet and everything around it. */
function createSun() {
  const sun = new DirectionalLight();
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.normalBias = 0.025;
  Object.assign(sun.shadow.camera, { left: -3.6, right: 3.6, top: 3.6, bottom: -3.6, near: 1, far: 18 });
  return sun;
}

/** Create the lights, starting in the given landmark's mood. */
export function createDaylight(initial: LandmarkId) {
  const sun = createSun();
  const ambient = new HemisphereLight(0xffffff, 0x5a4a78, 1.25);
  const object = new Group();
  object.add(sun, ambient);
  let mood = moods[initial];

  /** Move towards the current mood by `seconds`. `Infinity` arrives at once. */
  function advance(seconds: number) {
    const amount = 1 - Math.exp(-changeSpeed * seconds);
    sun.color.lerp(mood.sun, amount);
    sun.position.lerp(mood.from, amount);
    sun.intensity = MathUtils.lerp(sun.intensity, mood.intensity, amount);
    ambient.color.lerp(mood.ambient, amount);
  }
  advance(Infinity);

  return {
    object,
    advance,
    /** Choose the light to move towards. */
    setMood(id: LandmarkId) {
      mood = moods[id];
    },
  };
}
