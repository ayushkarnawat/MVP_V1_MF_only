import type { GalleryCase } from "../uiTypes";

export const n4: GalleryCase = {
  name: "n4",
  page: "home",
  lasso: {
    d: "M668 482c6-26 60-36 104-24 34 9 38 36 6 47-38 13-104 9-111-14-2-9 5-19 16-25",
  },
  tip: { left: 640, top: 410, text: "15 to 18 Dec" },
  chips: [
    { kind: "page", key: "home", label: "a circle on Your family’s wealth" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  placeholder: "Ask about this part",
  turns: [
    {
      id: "t-n4",
      thread_id: "th-n4",
      language: "en",
      question: "I don’t understand this part.",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "chart",
          chart: "line",
          plain: "15 Dec to 18 Dec",
          points: [
            { x: "15 Dec", y: "range" },
            { x: "18 Dec", y: "range" },
          ],
        },
        {
          type: "sentence",
          text: "The line dipped here, then recovered by 20 December.",
          plain: "The line dipped here, then recovered by 20 December.",
        },
        {
          type: "figure",
          value: "−₹4,100",
          tone: "down",
          plain: "−₹4,100",
        },
        {
          type: "sentence",
          text: "That is **0.1%** of your total. It came from:",
          plain: "That is 0.1% of your total. It came from:",
        },
        {
          type: "rows",
          style: "bars",
          plain: "Mid Cap −₹6,900, Gold +₹2,800",
          rows: [
            { label: "Mid Cap", value: "−₹6,900", bar: 20, tone: "down" },
            { label: "Gold", value: "+₹2,800", bar: 12, tone: "up" },
          ],
        },
        {
          type: "sentence",
          text: "No money was taken out in these days, so all of it was market movement.",
          plain: "No money was taken out in these days, so all of it was market movement.",
        },
        {
          type: "next",
          style: "foot",
          check: "From daily prices, 15 to 18 December.",
          plain: "Show the working. Bigger falls this year.",
          items: [
            { label: "Show the working", do: { kind: "receipt", id: "r-n4" } },
            { label: "Bigger falls this year", do: { kind: "ask", text: "Bigger falls this year" } },
          ],
        },
      ],
    },
  ],
};
