import type { GalleryCase } from "../uiTypes";

export const liveCheckPayment: GalleryCase = {
  name: "live-check-payment",
  chips: [],
  turns: [],
  orderLive: true,
  sheet: {
    sheet: "order",
    id: "live-check-payment",
    title: "Before you press",
    subtitle: "Order screen from another app, read on this device",
    fields: [
      { key: "action", label: "Action", value: "Payment", kind: "text", unsure: false },
      { key: "card", label: "Card", value: "•••• •••• ••••", kind: "text", unsure: false },
      { key: "otp", label: "OTP", value: "Hidden", kind: "text", unsure: false },
    ],
    left: [],
    right: [
      { type: "figure", value: "I have not read this one", tone: "plain", plain: "I have not read this one" },
      {
        type: "rows",
        style: "checks",
        plain: "Checks",
        rows: [
          { label: "It shows a card number and an OTP box. I never need those.", mark: "nn", mark_text: "–" },
          { label: "Go back one step and show me the order screen.", mark: "nn", mark_text: "–" },
        ],
      },
    ],
  },
};
