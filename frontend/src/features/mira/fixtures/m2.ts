import type { GalleryCase } from "../uiTypes";

export const m2: GalleryCase = {
  name: "m2",
  page: "home",
  chips: [
    { kind: "page", key: "home", label: "Home" },
    { kind: "person", key: "family", label: "the whole family" },
    { kind: "period", key: "month", label: "this month" },
  ],
  greetingName: "Rohan",
  briefing: {
    id: "b-m2",
    since: "21 to 26 December",
    sentence: "",
    rows: [
      { label: "Two lots turn long term", sub: "Beacon Large Cap, next week" },
      { label: "One SIP did not arrive", sub: "Crest Mid Cap, due 10 December", warn: true },
      { label: "Your total rose ₹84,000", sub: "Since 30 November" },
    ],
    items: [],
    footer: "",
  },
  suggestions: [
    "Why did my total change this month?",
    "How is our money split?",
    "Which fund moved the most today?",
  ],
  placeholder: "Ask about your money",
  turns: [],
};
