import type { GalleryCase } from "../uiTypes";

export const liveCheckSell: GalleryCase = {
  name: "live-check-sell",
  chips: [],
  turns: [],
  orderLive: true,
  sheet: {
    sheet: "order",
    id: "live-check-sell",
    title: "Before you press",
    subtitle: "Order screen from another app, read on this device",
    fields: [
      { key: "action", label: "Action", value: "Redeem", kind: "text", unsure: false },
      { key: "fund", label: "Fund", value: "Alpha Flexi Cap", kind: "text", unsure: false },
      { key: "plan", label: "Plan", value: "Direct", kind: "text", unsure: false },
      { key: "amount", label: "Amount", value: "₹2,00,000", kind: "money", unsure: false },
      { key: "cta", label: "Button", value: "Confirm redemption", kind: "text", unsure: false },
    ],
    left: [],
    right: [
      { type: "figure", value: "You would receive about ₹1,98,867", tone: "plain", plain: "You would receive about ₹1,98,867" },
      {
        type: "rows",
        style: "checks",
        plain: "Checks",
        rows: [
          { label: "The folio is Rohan’s and it has enough units.", mark: "ok", mark_text: "✓" },
          { label: "₹380 exit load. ₹38,000 of this is less than a year old, and ₹21,000 of that turns one year old on 2 January.", mark: "q", mark_text: "1" },
          { label: "About ₹753 tax, on the newer units.", mark: "q", mark_text: "2" },
          { label: "Your note from June 2024: “This one is for Aarav’s college.”", mark: "q", mark_text: "3" },
        ],
      },
      { type: "sentence", text: "Facts, not advice. You decide.", plain: "Facts, not advice. You decide." },
    ],
  },
};
