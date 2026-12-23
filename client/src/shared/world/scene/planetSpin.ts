/** Rotation of the planet: turning to landmarks, following drags and settling after a flick. */
import { MathUtils } from "three";
import type { LandmarkId } from "../landmarkIds";

const fullTurn = Math.PI * 2;
/** How far, in radians, the planet spins into place when it first appears. */
const entranceTurn = 2.2;
const settleSpeed = 3.2;

/** The part of a landmark this module needs: which one it is and its angle around the planet. */
type Stop = { id: LandmarkId; turn: number };

/** Track the planet's rotation. With `instant`, it jumps to landmarks instead of spinning. */
export function createPlanetSpin(stops: Stop[], initial: LandmarkId, instant: boolean) {
  let goal = rotationFor(initial, 0);
  let rotation = goal + (instant ? 0 : entranceTurn);
  let dragging = false;

  /** The rotation nearest to `from` that brings a landmark to the front. */
  function rotationFor(id: LandmarkId, from: number) {
    const facing = -stops.find(stop => stop.id === id)!.turn;
    return facing + Math.round((from - facing) / fullTurn) * fullTurn;
  }

  /** The landmark that needs the smallest turn to reach the front. */
  function nearestTo(from: number) {
    const distance = (id: LandmarkId) => Math.abs(rotationFor(id, from) - from);
    return stops.reduce((best, { id }) => (distance(id) < distance(best) ? id : best), stops[0].id);
  }

  return {
    /** Head for a landmark, taking the shorter way round. */
    face(id: LandmarkId) {
      goal = rotationFor(id, goal);
    },
    /** Follow the pointer by the given angle. */
    drag(radians: number) {
      dragging = true;
      rotation += radians;
    },
    /** Let go, carry on by `flick` radians, and return the landmark to settle on. */
    release(flick: number) {
      dragging = false;
      goal = rotation + flick;
      return nearestTo(goal);
    },
    /** Move on by `seconds` and return the new rotation in radians. */
    advance(seconds: number) {
      if (!dragging) rotation = instant ? goal : MathUtils.damp(rotation, goal, settleSpeed, seconds);
      return rotation;
    },
    /** Whether the planet still has some way to turn by itself. */
    isTurning: () => !dragging && Math.abs(rotation - goal) > 0.0005,
  };
}
