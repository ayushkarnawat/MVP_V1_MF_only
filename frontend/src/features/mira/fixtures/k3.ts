import type { GalleryCase } from "../uiTypes";

export const k3: GalleryCase = {
  name: "k3",
  page: "mutual-funds",
  talk: true,
  chips: [
    { kind: "page", key: "mutual-funds", label: "Mutual funds" },
    { kind: "person", key: "family", label: "all" },
  ],
  placeholder: "Say anything",
  turns: [
    {
      id: "t-k3-1",
      thread_id: "th-k3",
      language: "en",
      question: "Honestly, I’m getting nervous about all this.",
      route: "model",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "That makes sense after a week like this. For scale: IT is 18.4% of the family’s money, and this move cost Nova ₹6,190.",
          plain: "That makes sense after a week like this. For scale: IT is 18.4% of the family’s money, and this move cost Nova ₹6,190.",
        },
        {
          type: "sentence",
          text: "You wrote in January 2025: <q>Panicked in the fall. Waited. Glad I did.</q> That fall took 14.2%, and it came back in 7 months. The next one may not.",
          plain: "You wrote in January 2025: Panicked in the fall. Waited. Glad I did. That fall took 14.2%, and it came back in 7 months. The next one may not.",
        },
      ],
    },
    {
      id: "t-k3-2",
      thread_id: "th-k3",
      language: "en",
      question: "what if IT falls 10% more?",
      route: "model",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "About **₹87,500** off the family total, if nothing else moves. Nova takes nearly half of it. It is the fund you kept for Aarav’s college in 2032.",
          plain: "About ₹87,500 off the family total, if nothing else moves. Nova takes nearly half of it. It is the fund you kept for Aarav’s college in 2032.",
        },
        {
          type: "next",
          style: "pills",
          plain: "Show the sum, Both sides of staying",
          items: [
            { label: "Show the sum", primary: true, do: { kind: "ask", text: "Show the sum" } },
            { label: "Both sides of staying", do: { kind: "ask", text: "Both sides of staying" } },
          ],
        },
      ],
    },
  ],
};
