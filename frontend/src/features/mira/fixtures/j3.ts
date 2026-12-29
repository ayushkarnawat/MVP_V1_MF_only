import type { GalleryCase } from "../uiTypes";

export const j3: GalleryCase = {
  name: "j3",
  chips: [],
  turns: [],
  drawer: {
    stage: "sorted",
    pileMore: "And 3 more",
    pileBgs: ["#DCFCE7", "#DBEAFE", "#FEF3C7", "#EDE9FE", "#DBEAFE", "#DCFCE7", "#FFE4E6", "#EDE9FE", "#EEEEEE"],
  },
  job: {
    id: "j3-job",
    kind: "papers",
    status: "needs",
    title: "12 papers, sorted",
    person: null,
    steps: [],
    fields: [],
    toast: null,
    can_undo: false,
    needs: null,
    papers: [
      { id: "p0", name: "CAS", kind: "PDF", place: "portfolio", person: "Rohan", note: "" },
      { id: "p1", name: "Health policy", kind: "PDF, 24 pages", place: "vault", person: "Meera", note: "" },
      { id: "p2", name: "Jewellery bill", kind: "Photo", place: "gold", person: null, note: "" },
      { id: "p3", name: "Sale deed", kind: "PDF", place: "property", person: null, note: "" },
      { id: "p4", name: "FD receipt", kind: "Photo", place: "vault", person: "Suresh", note: "" },
      { id: "p5", name: "Nominee letter", kind: "PDF", place: "portfolio", person: "Suresh", note: "" },
      { id: "p6", name: "Gains report", kind: "PDF", place: "left_out", person: "Rohan", note: "" },
      { id: "p7", name: "Loan statement", kind: "PDF", place: "property", person: null, note: "" },
      { id: "p8", name: "CAS again", kind: "PDF", place: "left_out", person: null, note: "" },
    ],
    blocks: [
      {
        type: "rows",
        style: "checks",
        plain: "Where they go",
        rows: [
          { label: "Portfolio, 1 paper", sub: "14 new transactions for Rohan", mark: "ok", mark_text: "1" },
          { label: "Vault, 5 papers", sub: "Health policy for Meera, FD receipt and nominee letter for Suresh, and 2 for Rohan", mark: "ok", mark_text: "5" },
          { label: "Property, 2 papers", sub: "Sale deed and loan statement, for the Whitefield flat", mark: "ok", mark_text: "2" },
          { label: "Reminders, 2 dates found", sub: "Health policy renews 4 March. FD matures 29 March.", mark: "ok", mark_text: "+" },
          { label: "Left out, 3 papers", sub: "One duplicate, one electricity bill, one blurred photo", mark: "nn", mark_text: "–" },
          { label: "One question", sub: "The jewellery bill is for 18.4 g of 22k gold. Whose is it?", mark: "q", mark_text: "?" },
        ],
      },
      {
        type: "next",
        style: "foot",
        plain: "Meera’s Suresh’s Mine Look at each one",
        items: [
          { label: "Meera’s", primary: true, do: { kind: "ask", text: "Meera’s" } },
          { label: "Suresh’s", do: { kind: "ask", text: "Suresh’s" } },
          { label: "Mine", do: { kind: "ask", text: "Mine" } },
          { label: "Look at each one", do: { kind: "ask", text: "Look at each one" } },
        ],
      },
    ],
  },
};
