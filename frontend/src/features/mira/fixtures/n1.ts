import type { GalleryCase } from "../uiTypes";

export const n1: GalleryCase = {
  name: "n1",
  chips: [],
  turns: [],
  pitch: {
    variant: "n1",
    text: "Sir, very good guaranteed plan. Pay only ₹1 lakh a year for 10 years and get ₹20 lakh in year 20.\nDouble your money, fully tax free. Offer closes 31 December.\nRegards, your relationship manager",
    claims: [
      { start: 15, end: 25, number: 2 },
      { start: 98, end: 115, number: 1 },
      { start: 123, end: 131, number: 3 },
      { start: 146, end: 157, number: 4 },
      { start: 173, end: 193, number: 5 },
    ],
    attribution: "Pasted by Rohan, 26 December",
    rateHeading: "If the same money grew at a rate you choose",
    bars: [
      { label: "You pay", value: "₹10,00,000", width: "40%", background: "var(--mira-ln2)" },
      { label: "Plan pays", value: "₹20,00,000", width: "80%", background: "var(--mira-ac)" },
      { label: "At 6%", value: "₹25,02,108", width: "100%", background: "var(--mira-gold)" },
    ],
    rateNote: "The 6% is Rohan’s own number. Drag it to try others.",
    rateSliderValue: "50",
    lead: "“Double your money” works out to",
    figure: "4.5% a year",
    checks: [
      { mark: "ok", mark_text: "✓", label: "Double your money", sub: "True as a total. The money goes in over 10 years and comes back in year 20, so it is 4.5% a year." },
      { mark: "q", mark_text: "?", label: "Guaranteed", sub: "The message does not say what is guaranteed. Ask for the page that does." },
      { mark: "q", mark_text: "?", label: "Tax free", sub: "It depends on the premium and the cover. The message gives no cover amount." },
      { mark: "nn", mark_text: "–", label: "Offer closes 31 December", sub: "Nothing here to check it against. Ask for it in writing." },
      { mark: "nn", mark_text: "–", label: "Relationship manager", sub: "No name or registration number. Ask for both." },
    ],
    footButtons: [
      { label: "Save to Promise Book", primary: true },
      { label: "Copy the 4 questions" },
      { label: "Show the working" },
    ],
  },
};
