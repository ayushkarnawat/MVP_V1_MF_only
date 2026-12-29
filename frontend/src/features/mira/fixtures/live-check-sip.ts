import type { GalleryCase } from "../uiTypes";

export const liveCheckSip: GalleryCase = {
  name: "live-check-sip",
  chips: [],
  turns: [],
  orderLive: true,
  sheet: {
    sheet: "order",
    id: "live-check-sip",
    title: "Before you press",
    subtitle: "Order screen from another app, read on this device",
    fields: [
      { key: "action", label: "Action", value: "Start SIP", kind: "text", unsure: false },
      { key: "fund", label: "Fund", value: "Crest Mid Cap", kind: "text", unsure: false },
      { key: "plan", label: "Plan", value: "Direct", kind: "text", unsure: false },
      { key: "date", label: "Date", value: "5th of each month", kind: "text", unsure: false },
      { key: "cta", label: "Button", value: "Start SIP", kind: "text", unsure: false },
    ],
    left: [],
    right: [
      { type: "figure", value: "The 5th is already your family’s heavy day", tone: "plain", plain: "The 5th is already your family’s heavy day" },
      {
        type: "rows",
        style: "checks",
        plain: "Checks",
        rows: [
          { label: "₹65,300 leaves on 5 January. This would make it ₹70,300.", mark: "ok", mark_text: "✓" },
          { label: "You already hold this fund, in the same plan.", mark: "q", mark_text: "1" },
          { label: "Exit load, if you sell within a year: 1%.", mark: "q", mark_text: "2" },
        ],
      },
      { type: "sentence", text: "Facts, not advice. You decide.", plain: "Facts, not advice. You decide." },
    ],
  },
};
