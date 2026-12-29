import type { GalleryCase } from "../uiTypes";

export const n2: GalleryCase = {
  name: "n2",
  chips: [
    { kind: "page", key: "photo", label: "a photo you added" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  brochure: {
    title: "NOVA FLEXI CAP",
    headline: "18% every year!",
    sub: "Invest ₹5 lakh today · ARN-000000",
    note: "Read on this device. The photo was not uploaded.",
  },
  turns: [
    {
      id: "t-n2",
      thread_id: "th-n2",
      language: "en",
      question: "Is what this brochure says right?",
      route: "checker",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "rows",
          style: "checks",
          plain: "Brochure checks",
          rows: [
            { mark: "nn", mark_text: "✕", label: "“18% every year”", sub: "Past 1, 3 and 5 years: 16.4%, 15.1% and 17.8% a year in the direct plan. None is 18%, and the regular plan earns less." },
            { mark: "ok", mark_text: "₹", label: "It is a regular plan", sub: "On ₹5 lakh over 10 years the regular plan would cost about ₹1.14 lakh more than the direct plan, if the fund grew 10% a year before costs." },
            { mark: "ok", mark_text: "31", label: "You already own much of it", sub: "31% of its shares are already in your family’s funds." },
            { mark: "ok", mark_text: "✓", label: "The seller", sub: "This distributor number is in AMFI’s list and is valid." },
          ],
        },
        {
          type: "next",
          style: "foot",
          plain: "Save to Promise Book",
          items: [
            { label: "Save to Promise Book", primary: true, do: { kind: "sheet", sheet: "promises" } },
            { label: "Questions to ask", do: { kind: "ask", text: "Questions to ask" } },
          ],
        },
      ],
    },
  ],
  placeholder: "Ask about this brochure",
  highlightBox: [264, 652, 684, 72],
};
