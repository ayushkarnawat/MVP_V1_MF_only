import type { GalleryCase } from "../uiTypes";

export const m3: GalleryCase = {
  name: "m3",
  page: "home",
  chips: [
    { kind: "page", key: "home", label: "Home" },
    { kind: "person", key: "family", label: "the whole family" },
    { kind: "period", key: "month", label: "this month" },
  ],
  highlightBox: [248, 236, 716, 507],
  placeholder: "Ask a follow-up",
  turns: [
    {
      id: "t-m3",
      thread_id: "th-m3",
      language: "en",
      question: "Why did my total change this month?",
      route: "pattern",
      chips: [],
      highlight: "home-wealth",
      test_version: false,
      blocks: [
        {
          type: "figure",
          value: "+₹84,000",
          tone: "up",
          caption: "Up since 30 November",
          plain: "Up since 30 November: +₹84,000",
        },
        {
          type: "chart",
          chart: "waterfall",
          plain: "From ₹46,71,900 on 30 November to ₹47,55,900 today",
          tabs: [
            { key: "family", label: "Family", on: true },
            { key: "rohan", label: "Rohan", on: false },
            { key: "papa", label: "Papa", on: false },
            { key: "meera", label: "Meera", on: false },
          ],
          points: [
            { x: "30 Nov", y: "4671900", amount: "₹46,71,900" },
            { x: "New money", y: "33000", amount: "+₹33,000" },
            { x: "Market", y: "51000", amount: "+₹51,000" },
            { x: "Today", y: "4755900", amount: "₹47,55,900" },
          ],
        },
        {
          type: "sentence",
          text: "**₹33,000** was new money. The market added **₹51,000**, split like this:",
          plain: "₹33,000 was new money. The market added ₹51,000, split like this:",
        },
        {
          type: "rows",
          style: "bars",
          plain: "Flexi Cap +₹38,200, Gold +₹14,600, Short Duration +₹3,400, Large Cap +₹2,500, Mid Cap −₹7,700",
          rows: [
            { label: "Flexi Cap", value: "+₹38,200", bar: 62, tone: "up" },
            { label: "Gold", value: "+₹14,600", bar: 24, tone: "up" },
            { label: "Short Duration", value: "+₹3,400", bar: 6, tone: "up" },
            { label: "Large Cap", value: "+₹2,500", bar: 4, tone: "up" },
            { label: "Mid Cap", value: "−₹7,700", bar: 13, tone: "down" },
          ],
        },
        {
          type: "next",
          style: "foot",
          check: "Figures checked. Prices of 24 Dec.",
          plain: "Show the working. See it on the page.",
          items: [
            { label: "Show the working", do: { kind: "receipt", id: "r-m3" } },
            { label: "See it on the page", do: { kind: "open", href: "/home", card: "home-wealth" } },
          ],
        },
      ],
    },
  ],
};
