import type { GalleryCase } from "../uiTypes";
import { liveLivesCollege } from "./live-lives-college";

export const liveLivesOneLife: GalleryCase = {
  ...liveLivesCollege,
  name: "live-lives-one-life",
  lives: {
    ...liveLivesCollege.lives!,
    selectedLife: 325,
    oneLife: {
      lead: "**Life number 325.** A brutal one. The worst fall was 49%, around 2031. Aarav’s fund ends at",
      big: "₹19.1 lakh",
      tail: "Short by **₹15.9 lakh**.",
      targetY: "10",
      points: [
        { x: "4.0", y: "58.6" },
        { x: "21.3", y: "57.1" },
        { x: "38.5", y: "53.5" },
        { x: "55.8", y: "50.9" },
        { x: "73.1", y: "48.9" },
        { x: "90.4", y: "46.7" },
        { x: "107.6", y: "46.7" },
        { x: "124.9", y: "45.4" },
        { x: "142.2", y: "42.2" },
        { x: "159.5", y: "40.5" },
        { x: "176.7", y: "39.6" },
        { x: "194.0", y: "32.7" },
        { x: "211.3", y: "39.1" },
        { x: "228.5", y: "40.7" },
        { x: "245.8", y: "40.9" },
        { x: "263.1", y: "46.0" },
        { x: "280.4", y: "42.2" },
        { x: "297.6", y: "44.0" },
        { x: "314.9", y: "48.6" },
        { x: "332.2", y: "49.8" },
        { x: "349.5", y: "47.4" },
        { x: "366.7", y: "44.3" },
        { x: "384.0", y: "43.7" },
      ],
    },
  },
};
