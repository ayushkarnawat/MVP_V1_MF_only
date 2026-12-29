import type { GalleryCase } from "../uiTypes";
import { liveLivesAll } from "./live-lives-all";

export const liveLivesOwnCard: GalleryCase = {
  ...liveLivesAll,
  name: "live-lives-own-card",
  lives: {
    ...liveLivesAll.lives!,
    activeKey: "new",
    ownMode: "card",
    question: "Take my parents to Europe",
    subtitle: "Did I get this right?",
    ownRows: [
      { label: "Cost today", value: "₹8 lakh" },
      { label: "When", value: "in 3 years" },
      { label: "Cost by then, prices up 6% a year", value: "₹9.5 lakh" },
    ],
  },
};
