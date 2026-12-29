import type { GalleryCase } from "../uiTypes";

export const m5: GalleryCase = {
  name: "m5",
  page: "tax",
  chips: [
    { kind: "page", key: "tax", label: "Tax & Gains" },
    { kind: "person", key: "family", label: "the whole family" },
    { kind: "period", key: "fy2627", label: "FY 2026-27" },
  ],
  highlightBox: [646, 322, 316, 256],
  placeholder: "Ask a follow-up",
  turns: [
    {
      id: "t-m5",
      thread_id: "th-m5",
      language: "en",
      question: "Why is my tax ₹16,780?",
      route: "pattern",
      chips: [],
      highlight: "mf-tax-working",
      test_version: false,
      blocks: [
        {
          type: "figure",
          value: "₹16,780",
          tone: "plain",
          caption: "Estimated tax this year",
          plain: "Estimated tax this year: ₹16,780",
        },
        {
          type: "sentence",
          text: "You sold funds held over a year at a gain of **₹1,86,400**. The first ₹1,25,000 is tax free.",
          plain: "You sold funds held over a year at a gain of ₹1,86,400. The first ₹1,25,000 is tax free.",
        },
        {
          type: "chart",
          chart: "split",
          plain: "₹1,25,000 tax free, ₹61,400 taxable",
          points: [
            { x: "tax_free", y: "125", label: "₹1,25,000 tax free" },
            { x: "taxable", y: "61.4", label: "₹61,400" },
          ],
        },
        {
          type: "rows",
          style: "lines",
          plain: "12.5% on ₹61,400 ₹7,675, 20% on short-term gain of ₹42,300 ₹8,460, Cess, 4% ₹645, Estimated tax ₹16,780",
          rows: [
            { label: "12.5% on ₹61,400", value: "₹7,675" },
            { label: "20% on short-term gain of ₹42,300", value: "₹8,460" },
            { label: "Cess, 4%", value: "₹645" },
            { label: "Estimated tax", value: "₹16,780", total: true },
          ],
        },
        {
          type: "next",
          style: "foot",
          check: "Matches the card on this page. An estimate, not tax advice.",
          plain: "Show the working. What does cess mean?",
          items: [
            { label: "Show the working", do: { kind: "receipt", id: "r-m5" } },
            { label: "What does cess mean?", do: { kind: "ask", text: "What does cess mean?" } },
          ],
        },
      ],
    },
  ],
};
