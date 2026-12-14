import type { AdminMe, TodayTile } from "../../lib/adminTypes";
import type { QueueRow } from "../../lib/adminModulesTypes";
export const qualityMockup: { tiles: TodayTile[]; rows: (QueueRow & { action_label: string })[] } = {
  tiles: [
    { key: "source_differences", label: "Source differences", value: "4", tone: "neutral", note: "linked automatically (T4)" },
    { key: "held_folios", label: "Held folios", value: "1", tone: "neg", note: "waiting for a person (T5)" },
    { key: "units_differ", label: "Units differ", value: "2", tone: "warn", note: "after import (T9)" },
    { key: "stuck_cams_requests", label: "Stuck CAMS requests", value: "3", tone: "warn", note: "older than 7 days" },
  ], rows: [
    { id: "held-alpha", kind: "held_ambiguous", account_label: "Family 7f3c", folio_label: "Alpha Flexi Cap ••••8841", what: "Held: 2 possible matches", side_a: { label: "CAS says", text: "Purchase ₹5,000 · 12 Nov · 41.812 units" }, side_b: { label: "MF Central says", text: "SIP ₹5,000 · 13 Nov · 41.812 units (twice)" }, action: "resolve", action_label: "Resolve" },
    { id: "units-crest", kind: "units_differ", account_label: "Family 7f3c", folio_label: "Crest Mid Cap ••••5530", what: "Units differ by 0.012", side_a: { label: "CAS says", text: "Closing 1,204.330" }, side_b: { label: "Our total", text: "Our total 1,204.318" }, action: "open", action_label: "Open" },
    { id: "linked-beacon", kind: "near_link", account_label: "Family 22b9", folio_label: "Beacon Large Cap ••••1203", what: "Linked: type label differs", side_a: { label: "CAS says", text: "Switch-in (merger)" }, side_b: { label: "MF Central says", text: "Purchase" }, action: "seen", action_label: "Seen" },
  ],
};
export const qualityEmpty = { tiles: qualityMockup.tiles.map(tile => ({ ...tile, value: "0" })), rows: [] };
export const qualityOps: AdminMe = { id: "ops-alpha", name: "Alpha", email: "alpha@example.test", role: "ops", permissions: ["jobs.view", "dataquality.run"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
export const qualitySupport: AdminMe = { ...qualityOps, role: "support", permissions: ["jobs.view"] };
