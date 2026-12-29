import type { GalleryCase } from "../uiTypes";

export const k6: GalleryCase = {
  name: "k6",
  page: "privacy",
  chips: [
    { kind: "page", key: "privacy", label: "Privacy" },
    { kind: "person", key: "rohan", label: "Rohan" },
  ],
  placeholder: "Ask about your money",
  turns: [
    {
      id: "t-k6",
      thread_id: "th-k6",
      language: "en",
      question: "What do you know about me?",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        {
          type: "rows",
          style: "cards",
          plain: "Memories",
          rows: [
            {
              label: "You are saving for Aarav’s college, 2032",
              sub: "From your Journal, 3 March 2024.",
              actions: [
                { label: "Right", do: { kind: "react", target: "memory", id: "mem-1", value: "right" } },
                { label: "Change", do: { kind: "react", target: "memory", id: "mem-1", value: "change" } },
                { label: "Forget", do: { kind: "react", target: "memory", id: "mem-1", value: "forget" } },
              ],
            },
            {
              label: "You keep any one sector under 20%",
              sub: "You told me on 12 December.",
              actions: [
                { label: "Right", do: { kind: "react", target: "memory", id: "mem-2", value: "right" } },
                { label: "Change", do: { kind: "react", target: "memory", id: "mem-2", value: "change" } },
                { label: "Forget", do: { kind: "react", target: "memory", id: "mem-2", value: "forget" } },
              ],
            },
            {
              label: "Falls worry you more than missing gains",
              sub: "My guess, from three chats. Is it right?",
              actions: [
                { label: "Yes", primary: true, do: { kind: "react", target: "memory", id: "mem-3", value: "yes" } },
                { label: "No", do: { kind: "react", target: "memory", id: "mem-3", value: "no" } },
              ],
            },
          ],
        },
        {
          type: "next",
          style: "foot",
          check: "Stored on our server. Never used to sell you anything.",
          plain: "Stored on our server. Never used to sell you anything.",
          items: [],
        },
      ],
    },
  ],
};
