import type { Paper } from "../types";
import type { GalleryCase } from "../uiTypes";

export const DRAWER_PAPERS_COMMON: { paper: Paper; bg: string }[] = [
  { bg: "#DCFCE7", paper: { id: "0", name: "CAMS statement", kind: "PDF", place: "portfolio", person: "Rohan", note: "Rohan. 14 new transactions" } },
  { bg: "#DBEAFE", paper: { id: "1", name: "Health policy", kind: "PDF", place: "vault", person: "Meera", note: "Meera. Renews 4 March, reminder set" } },
  { bg: "#FEF3C7", paper: { id: "2", name: "Jewellery bill", kind: "Photo", place: "question", person: null, note: "18.4 g, 22k. No name on it" } },
  { bg: "#EDE9FE", paper: { id: "3", name: "Sale deed", kind: "PDF", place: "property", person: null, note: "Whitefield flat" } },
  { bg: "#DBEAFE", paper: { id: "4", name: "FD receipt", kind: "Photo", place: "vault", person: "Suresh", note: "Suresh. Matures 29 March, reminder set" } },
  { bg: "#DCFCE7", paper: { id: "5", name: "Nominee letter", kind: "PDF", place: "vault", person: "Suresh", note: "Suresh. Matched to the gold fund" } },
  { bg: "#EEEEEE", paper: { id: "6", name: "CAMS statement", kind: "PDF, again", place: "left_out", person: null, note: "Same as the first one" } },
  { bg: "#FFE4E6", paper: { id: "7", name: "Gains report", kind: "PDF", place: "vault", person: "Rohan", note: "Rohan. Kept with tax papers" } },
  { bg: "#EDE9FE", paper: { id: "8", name: "Loan statement", kind: "PDF", place: "property", person: null, note: "Home loan on the Whitefield flat" } },
  { bg: "#FFE4E6", paper: { id: "9", name: "PAN card", kind: "Photo", place: "vault", person: "Rohan", note: "Rohan. Number hidden" } },
  { bg: "#EEEEEE", paper: { id: "10", name: "Electricity bill", kind: "PDF", place: "left_out", person: null, note: "Not a money paper we keep" } },
  { bg: "#EEEEEE", paper: { id: "11", name: "Dark photo", kind: "Photo", place: "left_out", person: null, note: "Too blurred to read" } },
];

export const liveDrawerStart: GalleryCase = {
  name: "live-drawer-start",
  chips: [],
  turns: [],
  drawer: {
    stage: "start",
    pileBgs: DRAWER_PAPERS_COMMON.map(x => x.bg),
    summaryText: "12 papers, still in a pile.",
  },
  job: {
    id: "lv-drawer",
    kind: "papers",
    status: "reading",
    title: "Empty the drawer",
    person: null,
    steps: [],
    fields: [],
    papers: DRAWER_PAPERS_COMMON.map(x => x.paper),
    blocks: [],
    needs: null,
    toast: null,
    can_undo: false,
  },
};
