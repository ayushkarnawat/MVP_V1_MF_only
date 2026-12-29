import type { GalleryCase } from "../uiTypes";

export const m8: GalleryCase = {
  name: "m8",
  page: "compare",
  chips: [
    { kind: "page", key: "compare", label: "Compare funds" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  highlightBox: [264, 652, 684, 72],
  placeholder: "Ask about these funds",
  turns: [
    {
      id: "t-m8",
      thread_id: "th-m8",
      language: "en",
      question: "Which of these repeats more of what we already own?",
      route: "pattern",
      chips: [],
      highlight: "explore-compare-overlap",
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "**Orbit Flexi Cap** shares more stocks with your family’s funds.",
          plain: "Orbit Flexi Cap shares more stocks with your family’s funds.",
        },
        {
          type: "rows",
          style: "overlap",
          plain: "Orbit 46%, Nova 31%",
          rows: [
            { label: "Orbit", value: "46%", bar: 46 },
            { label: "Nova", value: "31%", bar: 31 },
          ],
        },
        {
          type: "sentence",
          text: "The two funds also share **55%** with each other.",
          plain: "The two funds also share 55% with each other.",
        },
        {
          type: "sentence",
          text: "Overlap only shows shared stocks. It does not say which fund is better.",
          plain: "Overlap only shows shared stocks. It does not say which fund is better.",
        },
        {
          type: "next",
          style: "foot",
          check: "From holdings files of 31 Oct 2026.",
          plain: "Show the shared stocks. Compare costs.",
          items: [
            { label: "Show the shared stocks", do: { kind: "ask", text: "Show the shared stocks" } },
            { label: "Compare costs", do: { kind: "ask", text: "Compare costs" } },
          ],
        },
      ],
    },
  ],
};
