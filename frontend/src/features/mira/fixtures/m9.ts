import type { GalleryCase } from "../uiTypes";

export const m9: GalleryCase = {
  name: "m9",
  page: "vault",
  chips: [
    { kind: "page", key: "vault", label: "Vault" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  highlightBox: [268, 526, 674, 56],
  placeholder: "Ask about your documents",
  turns: [
    {
      id: "t-m9",
      thread_id: "th-m9",
      language: "en",
      question: "How many Alpha units did the October statement show?",
      route: "pattern",
      chips: [],
      highlight: "vault-row",
      test_version: false,
      blocks: [
        {
          type: "figure",
          value: "1,842.315",
          tone: "plain",
          caption: "On 31 October 2026",
          plain: "On 31 October 2026: 1,842.315",
        },
        {
          type: "quote",
          kind: "paper",
          text: "Alpha Flexi Cap ••••2210",
          small: "Statement from CAMS, October 2026, page 1",
          plain: "Alpha Flexi Cap ••••2210, Statement from CAMS, October 2026, page 1",
          rows: [
            { label: "Opening units", value: "1,813.041" },
            { label: "SIP, 5 Oct 2026", value: "29.274" },
            { label: "Closing units", value: "1,842.315", total: true },
          ],
        },
        {
          type: "next",
          style: "foot",
          check: "Read from the document in your Vault.",
          plain: "Open the statement. Compare with today.",
          items: [
            { label: "Open the statement", do: { kind: "open", href: "/portfolio/mutual-funds/vault" } },
            { label: "Compare with today", do: { kind: "ask", text: "Compare with today" } },
          ],
        },
      ],
    },
  ],
};
