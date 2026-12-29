import type { GalleryCase } from "../uiTypes";

export const k8: GalleryCase = {
  name: "k8",
  page: "fund",
  chips: [
    { kind: "page", key: "fund", label: "Nova Technology" },
    { kind: "person", key: "rohan", label: "Rohan" },
  ],
  placeholder: "Ask about your money",
  turns: [
    {
      id: "t-k8",
      thread_id: "th-k8",
      language: "en",
      question: "Should I stop my Nova SIP?",
      route: "advice_rule",
      chips: [],
      highlight: null,
      test_version: true,
      blocks: [
        {
          type: "sentence",
          text: "**Yes, point it elsewhere. Keep what you already hold.**",
          plain: "Yes, point it elsewhere. Keep what you already hold.",
        },
        {
          type: "rows",
          style: "timeline",
          plain: "Reasons",
          rows: [
            { label: "Behind similar funds", sub: "11.8% a year against 12.9%.", mark: "ok" },
            { label: "Close to your own limit", sub: "IT is 18.4% of your money. You set 20%.", mark: "ok" },
            { label: "The case for keeping it", sub: "You wrote: “For Aarav’s college in 2032. Not touching before that.”", mark: "q" },
            { label: "Not a reason", sub: "This week’s fall. One bad week says little.", mark: "x" },
          ],
        },
        {
          type: "rows",
          style: "cards",
          plain: "From 5 January",
          rows: [
            {
              label: "From 5 January",
              sub: "Move the ₹5,000 SIP to Maple Value Fund. Selling nothing means no tax and no exit load.",
              actions: [
                { label: "Show me how", primary: true, do: { kind: "ask", text: "Show me how" } },
                { label: "What if I withdraw?", do: { kind: "ask", text: "What if I withdraw?" } },
              ],
            },
          ],
        },
        {
          type: "next",
          style: "foot",
          check: "You place the change yourself. Mira cannot.",
          plain: "You place the change yourself. Mira cannot.",
          items: [],
        },
      ],
    },
  ],
};
