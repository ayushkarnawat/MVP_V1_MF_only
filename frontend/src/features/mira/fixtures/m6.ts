import type { GalleryCase } from "../uiTypes";

export const m6: GalleryCase = {
  name: "m6",
  page: "what-if",
  chips: [
    { kind: "page", key: "what-if", label: "What-If" },
    { kind: "person", key: "rohan", label: "Rohan" },
  ],
  fills: [
    { box: [283, 421], text: "Alpha Flexi Cap Fund" },
    { box: [297, 594], text: "2,00,000" },
  ],
  placeholder: "Ask a follow-up",
  turns: [
    {
      id: "t-m6",
      thread_id: "th-m6",
      language: "en",
      question: "If I take out ₹2 lakh from my flexi cap, what tax?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "figure",
          value: "₹1,98,867",
          tone: "plain",
          caption: "You would receive about",
          plain: "You would receive about ₹1,98,867",
        },
        {
          type: "chart",
          chart: "lots",
          plain: "Amount taken out ₹2,00,000: Bought 2023 and 2026",
          sliders: [
            {
              key: "amount",
              label: "Amount taken out",
              min: "50000",
              max: "300000",
              step: "1000",
              value: "200000",
              shown: "₹2,00,000",
            },
          ],
          points: [
            { x: "2023", y: "162", label: "Bought 2023" },
            { x: "2026", y: "38", label: "2026", tone: "warn" },
          ],
        },
        {
          type: "rows",
          style: "lines",
          plain: "Long-term gain ₹52,000, Tax on short-term gain ₹753, Exit load ₹380",
          rows: [
            { label: "Long-term gain, within the ₹1.25 lakh allowance", value: "₹52,000" },
            { label: "Tax on short-term gain", value: "₹753" },
            { label: "Exit load", value: "₹380" },
          ],
        },
        {
          type: "sentence",
          text: "Up to **₹1,62,000** comes from units bought in 2023. Above that, units bought in 2026 are used, which have an exit load.",
          plain: "Up to ₹1,62,000 comes from units bought in 2023. Above that, units bought in 2026 are used, which have an exit load.",
        },
        {
          type: "next",
          style: "foot",
          check: "A calculator, not a recommendation.",
          plain: "Fill in What-If. Show the working.",
          items: [
            { label: "Fill in What-If", primary: true, do: { kind: "open", href: "/portfolio/mutual-funds/what-if" } },
            { label: "Show the working", do: { kind: "receipt", id: "r-m6" } },
          ],
        },
      ],
    },
  ],
};
