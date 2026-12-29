import type { GalleryCase } from "../uiTypes";

export const liveSaySaved: GalleryCase = {
  name: "live-say-saved",
  chips: [
    { kind: "page", key: "home", label: "Home" },
    { kind: "person", key: "all", label: "all" },
  ],
  placeholder: "Tell Mira what to do",
  toast: { text: "Saved", onUndo: () => {} },
  say: {
    savedTitle: "Done",
    savedText: "In the real app this would now be saved.",
    examples: [
      "This is my statement, upload it",
      "Kal Mummy ke liye 10 gram gold liya 1.42 lakh mein",
      "Remind me 5 days before my SIP date",
      "Where do I change Papa's nominee?",
      "Note: Alpha Flexi Cap is for Aarav's college",
      "Sell my gold fund",
    ],
  },
  turns: [
    {
      id: "lv-say-2",
      thread_id: "lv-say-th",
      language: "en",
      question: "I bought 10 grams of gold for Mummy yesterday for 1.42 lakh",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [],
    },
  ],
};
