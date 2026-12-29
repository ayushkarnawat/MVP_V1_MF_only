import type { GalleryCase } from "../uiTypes";

export const j2: GalleryCase = {
  name: "j2",
  chips: [
    { kind: "page", key: "stmt", label: "your new statement" },
    { kind: "person", key: "rohan", label: "Rohan" },
  ],
  placeholder: "Say anything, or drop a file",
  staticToast: { text: "14 transactions added for Rohan", action: "Undo" },
  turns: [
    {
      id: "j2-t1",
      thread_id: "j2-th",
      language: "en",
      question: "Add these 14",
      route: "pattern",
      chips: [],
      highlight: null,
      test_version: false,
      blocks: [
        { type: "figure", value: "Done", tone: "plain", plain: "Done" },
        { type: "sentence", text: "Your statement now runs to 24 December.", plain: "Your statement now runs to 24 December." },
        {
          type: "rows",
          style: "lines",
          plain: "Summary",
          rows: [
            { label: "SIPs that went through", value: "9 of 9" },
            { label: "New fund", value: "Crest Mid Cap" },
            { label: "Old gap now closed", value: "June 2025" },
            { label: "Still missing a nominee", value: "1 folio", total: true },
          ],
        },
        { type: "sentence", text: "Want me to file the PDF in your Vault too?", plain: "Want me to file the PDF in your Vault too?" },
        {
          type: "next",
          style: "foot",
          check: "You can undo this from Activity at any time.",
          plain: "File it Undo",
          items: [
            { label: "File it", primary: true, do: { kind: "ask", text: "File it" } },
            { label: "Undo", do: { kind: "job", id: "j2", act: "undo" } },
          ],
        },
      ],
    },
  ],
};
