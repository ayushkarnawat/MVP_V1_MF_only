import type { GalleryCase } from "../types";

export const m4: GalleryCase = {
  name: "m4",
  page: "overview",
  chips: [
    { kind: "page", key: "overview", label: "Overview" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  placeholder: "Aage poochiye",
  turns: [
    {
      id: "t-m4",
      thread_id: "th-m4",
      language: "hi",
      question: "Beacon ki SIP band karu ya chalne du?",
      route: "advice_rule",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "Yeh faisla aapka hai. Unifolio investment salah nahi de sakta. Is SIP ke facts yeh hain:",
          plain: "Yeh faisla aapka hai. Unifolio investment salah nahi de sakta. Is SIP ke facts yeh hain:",
        },
        {
          type: "rows",
          style: "facts",
          plain: "Har mahine ₹10,000, Ab tak 31 kist, Total lagaya ₹3,10,000, Aaj ki value ₹3,64,200",
          rows: [
            { label: "Har mahine", value: "₹10,000" },
            { label: "Ab tak", value: "31 kist" },
            { label: "Total lagaya", value: "₹3,10,000" },
            { label: "Aaj ki value", value: "₹3,64,200" },
          ],
        },
        {
          type: "sentence",
          text: "Is dauraan sabse badi giravat **14.2%** thi.",
          plain: "Is dauraan sabse badi giravat 14.2% thi.",
        },
        {
          type: "next",
          style: "foot",
          check: "Sab figures check kiye gaye. Prices 24 Dec ke.",
          plain: "Working dikhao. SIP ki history kholo.",
          items: [
            { label: "Working dikhao", do: { kind: "receipt", id: "r-m4" } },
            { label: "SIP ki history kholo", do: { kind: "open", href: "/portfolio/mutual-funds" } },
          ],
        },
      ],
    },
  ],
};
