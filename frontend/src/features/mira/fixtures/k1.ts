import type { GalleryCase } from "../uiTypes";

export const k1: GalleryCase = {
  name: "k1",
  page: "home",
  popup: true,
  chips: [],
  turns: [],
  briefing: {
    id: "b-k1",
    since: "Since Thursday, 8:40 pm",
    sentence:
      "US tech fell after new chip export limits, and Indian IT shares slid too. You felt it in one place: **Nova Technology is down ₹6,190**. Your other funds more than made up for it, so the family is **up ₹10,210**.",
    rows: [
      { label: "Your money in IT companies", value: "₹8,75,000, or 18.4%" },
      { label: "Not in your prices yet", value: "Friday night in the US" },
    ],
    items: [
      { label: "What should I do?", primary: true, do: { kind: "ask", text: "What should I do?" } },
      { label: "How do you know?", do: { kind: "ask", text: "How do you know?" } },
      { label: "Talk about it", do: { kind: "focus" } },
      { label: "Not useful", do: { kind: "react", target: "briefing", id: "b-k1", value: "not_useful" } },
    ],
    footer: "Prices of 25 Dec. News checked at 7:15 am.",
  },
};
