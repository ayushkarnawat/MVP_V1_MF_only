import type { GalleryCase } from "../uiTypes";
import { DRAWER_PAPERS_COMMON } from "./live-drawer-start";

export const liveDrawerSorted: GalleryCase = {
  name: "live-drawer-sorted",
  chips: [],
  turns: [],
  drawer: {
    stage: "sorted",
    pileBgs: DRAWER_PAPERS_COMMON.map(x => x.bg),
    summaryTitle: "9 papers are ready, 3 are left out.",
    summaryText: "The jewellery bill has no name. Whose is it?",
    choices: ["Meera’s", "Suresh’s", "Rohan’s"],
  },
  job: {
    id: "lv-drawer-sorted",
    kind: "papers",
    status: "needs",
    title: "Empty the drawer",
    person: null,
    steps: [],
    fields: [],
    papers: DRAWER_PAPERS_COMMON.map(x => x.paper),
    blocks: [],
    needs: { kind: "person", text: "The jewellery bill has no name. Whose is it?" },
    toast: null,
    can_undo: false,
  },
};
