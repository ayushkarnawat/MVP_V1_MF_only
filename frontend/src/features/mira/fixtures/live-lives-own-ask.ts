import type { GalleryCase } from "../uiTypes";
import { liveLivesAll } from "./live-lives-all";

export const liveLivesOwnAsk: GalleryCase = {
  ...liveLivesAll,
  name: "live-lives-own-ask",
  lives: {
    ...liveLivesAll.lives!,
    activeKey: "new",
    ownMode: "ask",
    ownExamples: [
      "Take my parents to Europe in 2029, around 8 lakh",
      "My sister’s wedding in 3 years, 15 lakh",
      "Start a bakery, 12 lakh",
    ],
    question: "What are you saving for?",
    subtitle: "Say it in your own words, with a rough cost and when.",
  },
};
