import type { GalleryCase } from "../uiTypes";

export const j1: GalleryCase = {
  name: "j1",
  chips: [
    { kind: "page", key: "file", label: "a file you gave me" },
    { kind: "person", key: "rohan", label: "Rohan" },
  ],
  attachment: { badge: "PDF", name: "cams-statement.pdf" },
  placeholder: "Say anything, or drop a file",
  turns: [
    {
      id: "j1-t1",
      thread_id: "j1-th",
      language: "en",
      question: "This is my statement. Can you upload it for me?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "rows",
          style: "steps",
          plain: "Steps",
          rows: [
            { label: "It is a CAMS and KFintech statement", sub: "1 April 2025 to 24 December 2026", mark: "ok" },
            { label: "Opened with your password", sub: "Typed in a safe box. It never enters the chat.", mark: "ok" },
            { label: "It is yours, Rohan", sub: "The name and PAN match your profile", mark: "ok" },
            { label: "231 transactions are already here", sub: "Skipped, so nothing is counted twice", mark: "skip" },
            { label: "14 are new, in 3 funds", sub: "One fund is new to you: Crest Mid Cap", mark: "ok" },
          ],
        },
        {
          type: "next",
          style: "foot",
          plain: "Add these 14 Show me first Cancel",
          items: [
            { label: "Add these 14", primary: true, do: { kind: "job", id: "j1", act: "confirm" } },
            { label: "Show me first", do: { kind: "ask", text: "Show me first" } },
            { label: "Cancel", do: { kind: "job", id: "j1", act: "cancel" } },
          ],
        },
      ],
    },
  ],
};
