import type { GalleryCase } from "../uiTypes";

export const m11: GalleryCase = {
  name: "m11",
  chips: [],
  turns: [],
  adminShot: {
    dateNote: "Today, 26 December 2026. Sample figures.",
    switches: [
      { label: "Mira, staff only", on: true },
      { label: "AI model", on: false },
    ],
    tiles: [
      { label: "Questions", value: "184" },
      { label: "Answered by rules", value: "71%" },
      { label: "Asked to clarify", value: "17%" },
      { label: "Slowest 5%", value: "0.9 s" },
      { label: "Stopped by advice check", value: "2" },
    ],
    topics: [
      { label: "Why my total changed", pct: 100, count: "52", note: "None reported" },
      { label: "Tax and sales", pct: 71.15384615384616, count: "37", note: "None reported" },
      { label: "How money is split", pct: 55.769230769230774, count: "29", note: "None reported" },
      { label: "SIPs", pct: 40.38461538461539, count: "21", note: "None reported" },
      { label: "Fund overlap", pct: 26.923076923076923, count: "14", note: "1 reported" },
      { label: "Journal and Vault", pct: 17.307692307692307, count: "9", note: "None reported" },
      { label: "Not covered yet", pct: 42.30769230769231, count: "22", note: "See topics" },
    ],
    needs: [
      { title: "Explainer due for review", detail: "Tax on debt funds", badge: "Needs legal OK", warn: true },
      { title: "Reported answer", detail: "Receipt 4F2A, fund overlap", badge: "Open" },
    ],
    health: [
      { label: "Last test run", sub: "Required before the model can be turned on", value: "989 of 1,000", ok: true },
      { label: "AI model", value: "Loaded, switched off" },
      { label: "Daily limit reached", value: "0 people" },
    ],
  },
};
