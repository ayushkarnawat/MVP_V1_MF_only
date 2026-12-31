import type { GalleryCase } from "../uiTypes";

export const n6: GalleryCase = {
  name: "n6",
  chips: [
    { kind: "page", key: "shot", label: "a screenshot you added" },
    { kind: "person", key: "rohan", label: "Rohan" },
  ],
  placeholder: "Ask about this screenshot",
  phoneShot: {
    title: "My holdings",
    rows: [
      { label: "Orbit Flexi Cap", value: "₹84,120" },
      { label: "Nova Flexi Cap", value: "₹1,12,400" },
      { label: "Sigma Index Fund", value: "₹52,900" },
    ],
    badge: "Read on this device",
  },
  turns: [
    {
      id: "n6-t1",
      thread_id: "n6-th",
      language: "en",
      question: "Add these to my portfolio.",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        { type: "sentence", text: "I read **3 funds**. One figure is unclear, so please check it.", plain: "I read 3 funds. One figure is unclear, so please check it." },
        {
          type: "rows",
          style: "table",
          head: ["Fund", "Units", "Value"],
          plain: "Holdings table",
          rows: [
            { label: "Orbit Flexi Cap, Direct", cells: ["412.306", "₹84,120"] },
            { label: "Nova Flexi Cap, Regular", cells: ["1,020.550", "₹1,12,400"] },
            { label: "Sigma Index Fund, Direct", cells: ["88_.140", "₹52,900"], warn: true, open_cells: [{ cell: 0, field: "row_1_units" }] },
          ],
        },
        {
          type: "missing",
          title: "One digit is hard to read",
          text: "Sigma Index Fund, units. The value suggests 881.140.",
          plain: "One digit is hard to read Sigma Index Fund, units. The value suggests 881.140.",
        },
        { type: "sentence", text: "This picture shows totals only. For tax and yearly return, add the full statement.", plain: "This picture shows totals only. For tax and yearly return, add the full statement." },
        {
          type: "next",
          style: "foot",
          plain: "Check in the import page Get my statement",
          items: [
            { label: "Check in the import page", primary: true, do: { kind: "open", href: "/import" } },
            { label: "Get my statement", do: { kind: "ask", text: "Get my statement" } },
          ],
        },
      ],
    },
  ],
};
