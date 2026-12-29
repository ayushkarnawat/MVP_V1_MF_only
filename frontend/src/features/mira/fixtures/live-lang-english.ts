import type { GalleryCase } from "../uiTypes";

export const liveLangEnglish: GalleryCase = {
  name: "live-lang-english",
  page: "home",
  chips: [],
  turns: [],
  placeholder: "Ask about your money",
  liveLang: {
    lang: "en",
    lookingAt: "Looking at Home for all",
    question: "Why did my total go up?",
    lead: "Your family's total is up ₹84,000 since 30 November.",
    rows: [
      { label: "New money", value: "₹33,000" },
      { label: "Market", value: "₹51,000" },
      { label: "Total today", value: "₹47,55,900" },
    ],
    check: "✓ 4 figures checked",
    buttons: [
      "Why did my total go up?",
      "What leaves this month?",
      "How much tax if I sell ₹2,00,000?",
    ],
  },
};
