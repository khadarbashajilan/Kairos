/** Buttons for exploring what Kairos does. */
import type { LandmarkId } from "../../shared/world/landmarkIds";
import { features } from "./features";

type FeaturePickerProps = {
  selected: LandmarkId;
  onSelect: (landmark: LandmarkId) => void;
};

/** One button per feature, with a line about the selected one. */
export function FeaturePicker({ selected, onSelect }: FeaturePickerProps) {
  const current = features.find(feature => feature.landmark === selected);

  return (
    <div className="feature-picker">
      <div className="feature-options" role="group" aria-label="Explore Kairos">
        {features.map(({ landmark, name }) => (
          <button key={landmark} type="button" aria-pressed={landmark === selected}
            onClick={() => onSelect(landmark)}>
            {name}
          </button>
        ))}
      </div>
      {/* Announced by screen readers when a button or a drag changes it. */}
      <p aria-live="polite">
        {current && <><strong>{current.availability}.</strong> {current.description}</>}
      </p>
    </div>
  );
}
