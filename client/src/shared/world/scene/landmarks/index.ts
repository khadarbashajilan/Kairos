/** Builds the landmarks and spaces them around the top of the planet. */
import { Vector3 } from "three";
import { landmarkIds, type LandmarkId } from "../../landmarkIds";
import { standOnSphere, type WorldPart } from "../parts";
import { plateauHeight, seaRadius } from "../terrain";
import { createNotebookCottage } from "./notebookCottage";
import { createRoutineWindmill } from "./routineWindmill";
import { createTargetSummit } from "./targetSummit";

const builders: Record<LandmarkId, () => WorldPart> = {
  notes: createNotebookCottage,
  targets: createTargetSummit,
  routines: createRoutineWindmill,
};

/** Angle down from the north pole, in radians. */
const landmarkTilt = 0.6;
/** Sinks foundations slightly so no gap shows where the ground curves away. */
const foundationDepth = 0.02;

/** A landmark with its angle around the planet and the direction it stands in from the centre. */
type Landmark = WorldPart & { id: LandmarkId; turn: number; direction: Vector3 };

/** Build every landmark, evenly spaced on the plateau. */
export function createLandmarks(): Landmark[] {
  return landmarkIds.map((id, index) => {
    const part = builders[id]();
    const turn = (index / landmarkIds.length) * Math.PI * 2;
    const direction = new Vector3().setFromSphericalCoords(1, landmarkTilt, turn);
    standOnSphere(part.object, landmarkTilt, turn, seaRadius + plateauHeight - foundationDepth);
    return { ...part, id, turn, direction };
  });
}
