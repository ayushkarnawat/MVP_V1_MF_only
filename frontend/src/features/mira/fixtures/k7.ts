import type { GalleryCase } from "../uiTypes";

export const k7: GalleryCase = {
  name: "k7",
  page: "home",
  chips: [
    { kind: "page", key: "home", label: "Home" },
    { kind: "person", key: "family", label: "all" },
  ],
  placeholder: "Ask about your money",
  turns: [
    {
      id: "t-k7",
      thread_id: "th-k7",
      language: "en",
      question: "Where should my next ₹10,000 go?",
      route: "advice_rule",
      chips: [],
      highlight: null,
      test_version: true,
      blocks: [
        {
          type: "rows",
          style: "cards",
          plain: "Three options",
          rows: [
            {
              label: "1. Maple Value Fund",
              sub: "Scores well, fits your 2032 goal, and shares only 19% with what you own.",
            },
            {
              label: "2. Steady Short Term Debt",
              sub: "You hold less steady money than a 2032 goal needs.",
            },
            {
              label: "3. No fund. Repay ₹10,000 of the home loan",
              sub: "Saves 8.6% interest, for certain.",
            },
          ],
        },
        {
          type: "sentence",
          text: "**I would pick the first,** because your emergency money is already in place.",
          plain: "I would pick the first, because your emergency money is already in place.",
        },
        {
          type: "next",
          style: "pills",
          plain: "Why these?, What could go wrong?, Makes sense, Does not",
          items: [
            { label: "Why these?", primary: true, do: { kind: "ask", text: "Why these?" } },
            { label: "What could go wrong?", do: { kind: "ask", text: "What could go wrong?" } },
            { label: "Makes sense", do: { kind: "react", target: "suggestion", id: "t-k7", value: "makes_sense" } },
            { label: "Does not", do: { kind: "react", target: "suggestion", id: "t-k7", value: "does_not" } },
          ],
        },
        {
          type: "next",
          style: "foot",
          check: "Picked by fixed rules on 25 Dec. Past returns may not repeat.",
          plain: "Picked by fixed rules on 25 Dec. Past returns may not repeat.",
          items: [],
        },
      ],
    },
  ],
};
