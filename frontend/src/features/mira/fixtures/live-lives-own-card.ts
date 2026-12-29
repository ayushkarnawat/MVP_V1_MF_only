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
    ownDraft: {
      name: "Take my parents to Europe",
      costToday: "₹8 lakh",
      when: "in 3 years",
      costByThen: "₹9.5 lakh",
      amount: "800000",
      target_date: "2029-12-31",
    },
  },
};
