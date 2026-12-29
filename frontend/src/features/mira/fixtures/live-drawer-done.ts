import type { GalleryCase } from "../uiTypes";
import { DRAWER_PAPERS_COMMON } from "./live-drawer-start";

export const liveDrawerDone: GalleryCase = {
  name: "live-drawer-done",
  chips: [],
  turns: [],
  toast: { text: "9 papers saved", onUndo: () => {} },
  drawer: {
    stage: "done",
    pileBgs: DRAWER_PAPERS_COMMON.map(x => x.bg),
    summaryTitle: "Drawer empty",
    summaryText: "9 papers saved in their places. You can still undo everything.",
  },
  job: {
    id: "lv-drawer-done",
    kind: "papers",
    status: "done",
    title: "Empty the drawer",
    person: null,
    steps: [],
    fields: [],
    papers: DRAWER_PAPERS_COMMON.map((x, idx) =>
      idx === 2
        ? { ...x.paper, place: "gold", person: "Meera", note: "Meera. 18.4 g, 22k gold" }
        : x.paper,
    ),
    blocks: [],
    needs: null,
    toast: "9 papers saved",
    can_undo: true,
  },
};
