import type { GalleryCase } from "../uiTypes";

export const livePitchResult: GalleryCase = {
  name: "live-pitch-result",
  chips: [],
  turns: [],
  pitch: {
    variant: "live",
    text: "Sir, guaranteed plan. Pay ₹1 lakh a year for 10 years and get ₹20 lakh in year 20. Double your money, tax free. Offer closes 31 December.",
    sliders: [
      { key: "pay", label: "You pay each year", min: "10000", max: "500000", step: "5000", value: "100000", shown: "₹1,00,000" },
      { key: "years", label: "For", min: "1", max: "25", step: "1", value: "10", shown: "10 years" },
      { key: "get", label: "You get", min: "100000", max: "10000000", step: "50000", value: "2000000", shown: "₹20,00,000" },
      { key: "end", label: "At the end of", min: "2", max: "40", step: "1", value: "20", shown: "year 20" },
      { key: "rate", label: "Compare with a rate you choose", min: "0", max: "12", step: "0.5", value: "6", shown: "6.0%" },
    ],
    lead: "You pay ₹10,00,000 in all and get ₹20,00,000 at the end of year 20. That works out to",
    figure: "4.5% a year",
    bars: [
      { label: "You pay", value: "₹10,00,000", width: "39.96629396743084%", background: "var(--mira-muted)" },
      { label: "Plan pays", value: "₹20,00,000", width: "79.93258793486169%", background: "#22C55E" },
      { label: "At 6.0%", value: "₹25,02,108", width: "100%", background: "#2563EB" },
    ],
    checks: [
      { mark: "ok", mark_text: "✓", label: "The return", sub: "Worked out above from the amounts and years in the message." },
      { mark: "q", mark_text: "?", label: "Guaranteed", sub: "Ask which page of the policy or offer document says what is guaranteed." },
      { mark: "q", mark_text: "?", label: "Doubles your money", sub: "A total, not a yearly return. Look at the yearly figure above." },
      { mark: "q", mark_text: "?", label: "Tax free", sub: "It depends on the product, the premium and the cover. Ask which rule applies." },
      { mark: "q", mark_text: "?", label: "Limited time", sub: "Ask for the closing date in writing." },
      { mark: "nn", mark_text: "–", label: "The seller", sub: "No registration number in the message. Ask for one." },
    ],
  },
};
