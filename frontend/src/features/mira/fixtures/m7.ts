import type { GalleryCase } from "../uiTypes";

export const m7: GalleryCase = {
  name: "m7",
  page: "fund",
  chips: [
    { kind: "page", key: "fund", label: "Alpha Flexi Cap" },
    { kind: "person", key: "family", label: "the whole family" },
  ],
  placeholder: "Ask about this fund",
  turns: [
    {
      id: "t-m7",
      thread_id: "th-m7",
      language: "en",
      question: "Why did I keep this after the manager changed?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "sentence",
          text: "You wrote this on 2 July 2026:",
          plain: "You wrote this on 2 July 2026:",
        },
        {
          type: "quote",
          kind: "note",
          text: "“Will review after 6 months instead of exiting now.”",
          small: "Journal note, linked to Alpha Flexi Cap Fund",
          plain: "Will review after 6 months instead of exiting now. Journal note, linked to Alpha Flexi Cap Fund",
        },
        {
          type: "sentence",
          text: "Since that note:",
          plain: "Since that note:",
        },
        {
          type: "rows",
          style: "facts",
          plain: "This fund +19.1%, Its category +16.4%",
          rows: [
            { label: "This fund", value: "+19.1%", tone: "up" },
            { label: "Its category", value: "+16.4%" },
          ],
        },
        {
          type: "sentence",
          text: "The review date you set is **2 January 2027**, next Saturday.",
          plain: "The review date you set is 2 January 2027, next Saturday.",
        },
        {
          type: "next",
          style: "foot",
          check: "Your note is quoted, never rewritten.",
          plain: "Open the note. Remind me on 2 January.",
          items: [
            { label: "Open the note", do: { kind: "open", href: "/portfolio/mutual-funds/journal" } },
            { label: "Remind me on 2 January", do: { kind: "ask", text: "Remind me on 2 January" } },
          ],
        },
      ],
    },
  ],
};
