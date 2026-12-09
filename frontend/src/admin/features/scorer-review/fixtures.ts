import type { HeldPayload } from "./types";

export const heldMockup: HeldPayload = {
  as_of: "2026-11-30",
  rows: [
    {
      scheme_id: "00000000-0000-4000-8000-000000000001", fund_name: "Summit Mid Cap Fund", plan: "Regular",
      old_score: "77.0", old_band: "Good", new_score: "58.3", new_band: "Average", move: "−18.7",
      held_reason: "moved -18.7 points", why: "Moved more than 15 points",
    },
    {
      scheme_id: "00000000-0000-4000-8000-000000000002", fund_name: "Crest Small Cap Fund", plan: "Direct",
      old_score: "60.1", old_band: "Good", new_score: "41.9", new_band: "Below Average", move: "−18.2",
      held_reason: "moved -18.2 points", why: "Moved more than 15 points",
    },
    {
      scheme_id: "00000000-0000-4000-8000-000000000003", fund_name: "Orbit ELSS Tax Saver", plan: "Direct",
      old_score: "52.0", old_band: "Average", new_score: "69.0", new_band: "Good", move: "+17.0",
      held_reason: "moved +17.0 points", why: "Moved more than 15 points",
    },
  ],
};

export const heldEmpty: HeldPayload = { as_of: "2026-11-30", rows: [] };
export const scorerOwner = { permissions: ["scorer.review"] };
export const scorerViewer = { permissions: ["quality.view"] };
