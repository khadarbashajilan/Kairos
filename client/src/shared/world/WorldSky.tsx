/** The coloured backdrop that a 3D world is drawn on. */
import type { ReactNode } from "react";
import type { LandmarkId } from "./landmarkIds";
import "./world.css";

type WorldSkyProps = {
  /** Chooses the time of day: dawn for notes, midday for targets, dusk for routines. */
  landmark: LandmarkId;
  className?: string;
  children: ReactNode;
};

/**
 * Paints the sky for a landmark and fades when it changes.
 * Place one `WorldStage` anywhere inside. Its canvas fills this element.
 */
export function WorldSky({ landmark, className = "", children }: WorldSkyProps) {
  return (
    <div className={`world-sky ${className}`} data-landmark={landmark}>
      {children}
    </div>
  );
}
