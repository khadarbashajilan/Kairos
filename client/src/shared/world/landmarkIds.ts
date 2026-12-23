/**
 * Names of the places on the Kairos planet.
 * Kept free of Three.js so pages can use the names without loading the 3D code.
 */

/** Every landmark, in the order they stand around the planet. */
export const landmarkIds = ["notes", "targets", "routines"] as const;

export type LandmarkId = (typeof landmarkIds)[number];
