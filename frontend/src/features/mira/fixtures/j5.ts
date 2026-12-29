import type { GalleryCase } from "../uiTypes";

export const j5: GalleryCase = {
  name: "j5",
  page: "mutual-funds",
  highlightBox: [778, 248, 86, 38],
  lasso: { d: "M640 640C700 520 860 470 822 300", dashed: true },
  pointer: { left: 812, top: 276 },
  tip: { left: 842, top: 306, text: "Mira" },
  chips: [
    { kind: "page", key: "mutual-funds", label: "Mutual Funds" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  placeholder: "Say “next”, “back” or “stop”",
  turns: [
    {
      id: "t-j5",
      thread_id: "th-j5",
      language: "en",
      question: "Where do I see my tax for this year?",
      route: "pattern",
      chips: [],
      highlight: "mf-tax-tab",
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "It is under **Tax & Gains**. I am pointing at it now.",
          plain: "It is under Tax & Gains. I am pointing at it now.",
        },
        {
          type: "rows",
          style: "steps",
          plain: "Portfolio, then Mutual Fund. Tax & Gains. Choose the year.",
          rows: [
            { label: "Portfolio, then Mutual Fund", sub: "You are here", mark: "ok" },
            { label: "Tax & Gains", sub: "Press it, or say “go”", mark: "ask" },
            { label: "Choose the year", sub: "It opens on 2026-27", mark: "skip" },
          ],
        },
        {
          type: "next",
          style: "foot",
          plain: "Go. Let me press it.",
          items: [
            { label: "Go", primary: true, do: { kind: "open", href: "/portfolio/mutual-funds/tax-and-gains", card: "mf-tax-tab" } },
            { label: "Let me press it", do: { kind: "focus" } },
          ],
        },
      ],
    },
  ],
};
