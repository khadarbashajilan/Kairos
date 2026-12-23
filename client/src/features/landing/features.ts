/** The parts of Kairos introduced on the landing page. Edit this file to change their wording. */
import type { LandmarkId } from "../../shared/world/landmarkIds";

type Feature = {
  /** The landmark that stands for this feature on the planet. */
  landmark: LandmarkId;
  name: string;
  availability: string;
  description: string;
};

export const features: readonly Feature[] = [
  {
    landmark: "notes",
    name: "Notes",
    availability: "Ready now",
    description: "Capture ideas, meeting notes and plans.",
  },
  {
    landmark: "targets",
    name: "Tasks",
    availability: "Coming soon",
    description: "Set what needs doing, and the day to do it.",
  },
  {
    landmark: "routines",
    name: "Schedule",
    availability: "Coming soon",
    description: "Give repeating work a set time every day.",
  },
];
