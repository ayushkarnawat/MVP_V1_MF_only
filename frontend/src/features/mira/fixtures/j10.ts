import type { GalleryCase } from "../uiTypes";

export const j10: GalleryCase = {
  name: "j10",
  chips: [],
  turns: [],
  sheet: {
    sheet: "order",
    id: "j10",
    title: "Before you press",
    subtitle: "Order screen from another app, read on this device",
    fields: [
      { key: "action", label: "Action", value: "Redeem", kind: "text", unsure: false },
      { key: "fund", label: "Fund", value: "Alpha Flexi Cap", kind: "text", unsure: false },
      { key: "plan", label: "Plan", value: "Direct, Growth", kind: "text", unsure: false },
      { key: "folio", label: "Folio", value: "•••• 2210", kind: "text", unsure: false },
      { key: "amount", label: "Amount", value: "₹2,00,000", kind: "money", unsure: false },
      { key: "cta", label: "Button", value: "Confirm redemption", kind: "text", unsure: false },
    ],
    left: [
      { type: "sentence", text: "Read something wrong? Tap it to correct it.", small: true, plain: "Read something wrong? Tap it to correct it." },
    ],
    right: [
      { type: "figure", value: "₹1,98,867", tone: "plain", caption: "You would receive about", plain: "You would receive about ₹1,98,867" },
      {
        type: "rows",
        style: "checks",
        plain: "Checks",
        rows: [
          { label: "Right folio, and enough units", sub: "It is Rohan’s. You hold more than this amount.", mark: "ok", mark_text: "✓" },
          { label: "₹380 exit load", sub: "₹38,000 of this is less than a year old. ₹21,000 of that turns one year old on 2 January.", mark: "q", mark_text: "1" },
          { label: "About ₹753 tax", sub: "On the newer units. The older ones are within this year’s tax-free limit.", mark: "q", mark_text: "2" },
          { label: "You left yourself a note", sub: "“This one is for Aarav’s college.” Journal, 14 June 2024", mark: "q", mark_text: "3" },
        ],
      },
      {
        type: "next",
        style: "foot",
        check: "Facts, not advice. You decide.",
        plain: "Show the working Remind me on 2 January",
        items: [
          { label: "Show the working", primary: true, do: { kind: "receipt", id: "j10" } },
          { label: "Remind me on 2 January", do: { kind: "ask", text: "Remind me on 2 January" } },
        ],
      },
    ],
  },
};
