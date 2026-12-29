import type { GalleryCase } from "../uiTypes";

const SAY_EXAMPLES = [
  "This is my statement, upload it",
  "Kal Mummy ke liye 10 gram gold liya 1.42 lakh mein",
  "Remind me 5 days before my SIP date",
  "Where do I change Papa's nominee?",
  "Note: Alpha Flexi Cap is for Aarav's college",
  "Sell my gold fund",
];

export const liveSayCard: GalleryCase = {
  name: "live-say-card",
  chips: [
    { kind: "page", key: "home", label: "Home" },
    { kind: "person", key: "all", label: "all" },
  ],
  placeholder: "Tell Mira what to do",
  say: {
    examples: SAY_EXAMPLES,
  },
  turns: [
    {
      id: "lv-say-1",
      thread_id: "lv-say-th",
      language: "en",
      question: "I bought 10 grams of gold for Mummy yesterday for 1.42 lakh",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        { type: "sentence", text: "**Is this right? I have filled the Add Gold form.**", plain: "Is this right? I have filled the Add Gold form." },
        {
          type: "rows",
          style: "fields",
          plain: "Fields",
          rows: [
            { label: "For", value: "Meera" },
            { label: "What", value: "Gold, 10 g" },
            { label: "When", value: "28 Dec 2026" },
            { label: "Paid", value: "₹1,42,000" },
            { label: "Purity", value: "24k or 22k?", warn: true },
          ],
        },
        {
          type: "next",
          style: "foot",
          plain: "Add it",
          items: [{ label: "Add it", primary: true, do: { kind: "job", id: "lv-say", act: "confirm" } }],
        },
      ],
    },
  ],
};
