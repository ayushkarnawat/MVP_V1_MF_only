import type { AdminMe } from "../../lib/adminTypes";
import type { FlagRow } from "../../lib/adminModulesTypes";
function cells(local: boolean, staging: boolean, production: boolean): FlagRow["cells"] { return { local: { on: local, editable: false }, staging: { on: staging, editable: true }, production: { on: production, editable: false } }; }
export const flagsMockup: FlagRow[] = [
  { key: "mfcentral", label: "MF Central: Fetch button", note: "Add data, refresh, Add member. Hidden until the agreement is live (M6)", cells: cells(true, true, false), last_change: "Ayush K. · 26 Nov · \"UAT only\"" },
  { key: "vault_forwarding", label: "Vault: forwarding address", note: "Mail receiving live on staging", cells: cells(true, true, false), last_change: "N. R. · 29 Nov" },
  { key: "tutorial_links", label: "Tutorial links: SOA videos", note: "CAMS SOA and Gmail forwarding videos; KFintech written steps only", cells: cells(true, true, false), last_change: "Ayush K. · 28 Nov" },
  { key: "monthly_reminder_email", label: "Monthly reminder email", note: "04: on the 10th, 10:00 IST", cells: cells(false, true, false), last_change: "Ayush K. · 27 Nov" },
];
export const flagsOwner: AdminMe = { id: "owner-alpha", name: "Alpha", email: "alpha@example.test", role: "owner", permissions: ["flags.edit_staging", "flags.edit_production"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
export const flagsOps: AdminMe = { ...flagsOwner, id: "ops-alpha", role: "ops", permissions: ["flags.edit_staging"] };
