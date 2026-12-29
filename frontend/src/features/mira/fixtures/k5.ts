import type { GalleryCase } from "../uiTypes";

export const k5: GalleryCase = {
  name: "k5",
  page: "explore",
  talk: true,
  chips: [
    { kind: "page", key: "explore", label: "Explore" },
    { kind: "person", key: "family", label: "all" },
  ],
  placeholder: "Add a rule, such as “under 0.5% cost”",
  turns: [
    {
      id: "t-k5",
      thread_id: "th-k5",
      language: "en",
      question: "top 3 large cap funds?",
      route: "model",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "Top by what? Pick what matters to you and I will sort all 31.",
          plain: "Top by what? Pick what matters to you and I will sort all 31.",
        },
        {
          type: "next",
          style: "pills",
          plain: "5-year return, Lowest cost, Smaller falls",
          items: [
            { label: "5-year return", primary: true, do: { kind: "ask", text: "5-year return" } },
            { label: "Lowest cost", do: { kind: "ask", text: "Lowest cost" } },
            { label: "Smaller falls", do: { kind: "ask", text: "Smaller falls" } },
          ],
        },
        {
          type: "rows",
          style: "lines",
          plain: "1. Cedar Large Cap 16.9% a year, 2. Bharat Bluechip 16.1% a year, 3. Orbit Large Cap 15.8% a year",
          rows: [
            { label: "1. Cedar Large Cap", value: "16.9% a year" },
            { label: "2. Bharat Bluechip", value: "16.1% a year" },
            { label: "3. Orbit Large Cap", value: "15.8% a year" },
          ],
        },
        {
          type: "sentence",
          text: "Suresh already holds the second one. Cedar shares 58% of its shares with it, so adding it would mostly give you more of the same.",
          plain: "Suresh already holds the second one. Cedar shares 58% of its shares with it, so adding it would mostly give you more of the same.",
        },
        {
          type: "next",
          style: "foot",
          check: "Sorted by past return on 25 Dec. Not a recommendation.",
          plain: "Sorted by past return on 25 Dec. Not a recommendation.",
          items: [],
        },
      ],
    },
  ],
};
