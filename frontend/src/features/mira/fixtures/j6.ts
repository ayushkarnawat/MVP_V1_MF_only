import type { GalleryCase } from "../uiTypes";

export const j6: GalleryCase = {
  name: "j6",
  chips: [],
  turns: [],
  sheet: {
    sheet: "compare",
    id: "j6",
    title: "Why they do not match",
    subtitle: "Rohan’s mutual funds, 24 December",
    left: [
      {
        type: "rows",
        style: "cards",
        plain: "Totals",
        rows: [
          { label: "The other app, from your screenshot", value: "₹24,76,000", sub: "7 funds" },
          { label: "Unifolio", value: "₹25,20,600", sub: "8 funds" },
        ],
      },
      { type: "sentence", text: "The picture was read on this device.", small: true, plain: "The picture was read on this device." },
    ],
    right: [
      { type: "figure", value: "₹44,600", tone: "plain", caption: "Unifolio is higher by", plain: "Unifolio is higher by ₹44,600" },
      {
        type: "rows",
        style: "checks",
        plain: "Reasons",
        rows: [
          { label: "₹41,200: a fund the other app cannot see", sub: "Crest Mid Cap was bought through your bank, not through that app.", mark: "ok", mark_text: "1" },
          { label: "₹2,600: a different day’s price", sub: "It shows prices of 23 December. Unifolio has 24 December.", mark: "ok", mark_text: "2" },
          { label: "₹800: units not yet allotted", sub: "Your 23 December SIP is in your statement. The other app will show it soon.", mark: "ok", mark_text: "3" },
        ],
      },
      { type: "missing", title: "All ₹44,600 is explained", text: "Nothing is wrong in either app.", plain: "All ₹44,600 is explained Nothing is wrong in either app." },
      {
        type: "next",
        style: "foot",
        plain: "Show the working Save this check",
        items: [
          { label: "Show the working", primary: true, do: { kind: "receipt", id: "j6" } },
          { label: "Save this check", do: { kind: "ask", text: "Save this check" } },
        ],
      },
    ],
  },
};
