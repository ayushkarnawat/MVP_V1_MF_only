import type { GalleryCase } from "../uiTypes";

export const k4: GalleryCase = {
  name: "k4",
  page: "home",
  chips: [
    { kind: "page", key: "home", label: "Home" },
    { kind: "person", key: "family", label: "all" },
  ],
  placeholder: "Ask about your money",
  turns: [
    {
      id: "t-k4",
      thread_id: "th-k4",
      language: "en",
      question: "What should I look at?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "Three things stand out this month. Biggest first.",
          plain: "Three things stand out this month. Biggest first.",
        },
        {
          type: "rows",
          style: "cards",
          plain: "Three things stand out this month",
          rows: [
            {
              label: "1. IT is close to your own limit",
              sub: "You set 20% for any one sector. You are at 18.4%, and ₹5,000 more goes into Nova on the 5th.",
              actions: [
                { label: "What if I leave it?", primary: true, do: { kind: "ask", text: "What if I leave it?" } },
                { label: "What should I do?", do: { kind: "ask", text: "What should I do?" } },
              ],
            },
            {
              label: "2. Two funds do nearly the same job",
              sub: "Alpha Flexi and Bharat Bluechip share 61% of their shares.",
              actions: [{ label: "See the overlap", do: { kind: "ask", text: "See the overlap" } }],
            },
            {
              label: "3. Nova is behind similar funds",
              sub: "11.8% a year against 12.9%, over the time you held it.",
              actions: [{ label: "Compare", do: { kind: "ask", text: "Compare" } }],
            },
          ],
        },
        {
          type: "next",
          style: "foot",
          check: "Ranked by size in rupees and your own rules.",
          plain: "Ranked by size in rupees and your own rules.",
          items: [],
        },
      ],
    },
  ],
};
