import type { GalleryCase } from "../uiTypes";

export const liveOpenWhatToDo: GalleryCase = {
  name: "live-open-what-to-do",
  page: "home",
  chips: [
    { kind: "page", key: "home", label: "Home" },
    { kind: "person", key: "family", label: "all" },
  ],
  placeholder: "Ask anything about this",
  turns: [
    {
      id: "t-live-1",
      thread_id: "th-live",
      language: "en",
      question: "While you were away",
      route: "button",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "US tech fell after new chip export limits, and Indian IT shares slid too. You felt it in one place: **Nova Technology is down ₹6,190**. Your other funds more than made up for it, so the family is **up ₹10,210**.",
          plain: "US tech fell after new chip export limits, and Indian IT shares slid too.",
        },
        {
          type: "rows",
          style: "lines",
          plain: "IT exposure and US prices",
          rows: [
            { label: "Your money in IT companies", value: "₹8,75,000, or 18.4%" },
            { label: "Not in your prices yet", value: "Friday night in the US" },
          ],
        },
      ],
    },
    {
      id: "t-live-2",
      thread_id: "th-live",
      language: "en",
      question: "How do you know?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "rows",
          style: "timeline",
          plain: "Detective steps",
          rows: [
            { label: "Noticed", sub: "Nova fell 1.5% while your other funds rose." },
            { label: "Guess 1: a problem in the fund", sub: "No. Similar funds fell 1.4%.", mark: "x" },
            { label: "Guess 2: the whole market", sub: "No. It rose 0.4%.", mark: "x" },
            { label: "Guess 3: IT shares", sub: "Likely. They fell 2.6%, and two reports give the same reason.", mark: "ok" },
            { label: "Who it touches", sub: "Three people, through three funds." },
            { label: "Still open", sub: "Friday night’s US fall reaches Indian prices tonight.", mark: "q" },
          ],
        },
      ],
    },
    {
      id: "t-live-3",
      thread_id: "th-live",
      language: "en",
      question: "What should I do?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "Nothing today. One bad day is no reason to stop a SIP. One thing to plan before the 5th: IT is 18.4% of your money, your limit is 20%, and Nova has trailed similar funds. I would point that ₹5,000 at Maple Value Fund and keep what you already hold in Nova.",
          plain: "Nothing today. One bad day is no reason to stop a SIP.",
        },
        {
          type: "rows",
          style: "cards",
          plain: "Before 5 January",
          rows: [
            {
              label: "Before 5 January",
              sub: "Point the ₹5,000 SIP at Maple Value Fund. Keep what you hold in Nova. No tax and no exit load, because nothing is sold.",
            },
          ],
        },
      ],
    },
  ],
  followUps: [
    { label: "Should I be worried?", do: { kind: "ask", text: "Should I be worried?" } },
    { label: "Why did I buy Nova?", do: { kind: "ask", text: "Why did I buy Nova?" } },
    { label: "What if IT falls 10% more?", do: { kind: "ask", text: "What if IT falls 10% more?" } },
  ],
};
