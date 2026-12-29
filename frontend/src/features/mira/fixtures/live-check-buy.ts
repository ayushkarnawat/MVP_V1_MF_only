import type { GalleryCase } from "../uiTypes";

export const liveCheckBuy: GalleryCase = {
  name: "live-check-buy",
  chips: [],
  turns: [],
  orderLive: true,
  sheet: {
    sheet: "order",
    id: "live-check-buy",
    title: "Before you press",
    subtitle: "Order screen from another app, read on this device",
    fields: [
      { key: "action", label: "Action", value: "Buy", kind: "text", unsure: false },
      { key: "fund", label: "Fund", value: "Beacon Large Cap", kind: "text", unsure: false },
      { key: "plan", label: "Plan", value: "Regular", kind: "text", unsure: false },
      { key: "amount", label: "Amount", value: "₹50,000", kind: "money", unsure: false },
      { key: "cta", label: "Button", value: "Place order", kind: "text", unsure: false },
    ],
    left: [],
    right: [
      { type: "figure", value: "This is the regular plan. You hold the direct one.", tone: "plain", plain: "This is the regular plan. You hold the direct one." },
      {
        type: "rows",
        style: "checks",
        plain: "Checks",
        rows: [
          { label: "Same fund, two plans. The regular plan costs 1.62% a year and the direct plan 0.71%.", mark: "ok", mark_text: "✓" },
          { label: "On ₹50,000 that is about ₹455 more in the first year.", mark: "q", mark_text: "1" },
          { label: "The money would go into a new folio, not your existing one.", mark: "q", mark_text: "2" },
        ],
      },
      { type: "sentence", text: "Facts, not advice. You decide.", plain: "Facts, not advice. You decide." },
    ],
  },
};
