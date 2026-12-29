import type { GalleryCase } from "../uiTypes";
import { liveLivesAll } from "./live-lives-all";

export const liveLivesOwnAsk: GalleryCase = {
  ...liveLivesAll,
  name: "live-lives-own-ask",
  lives: {
    ...liveLivesAll.lives!,
    activeKey: "new",
    ownMode: "ask",
    question: "What are you saving for?",
    subtitle: "Say it in your own words, with a rough cost and when.",
  },
};
