import type { AdminMe } from "../../lib/adminTypes";
import type { ResultsData } from "./resultsApi";
export const resultsRunning: ResultsData = { execution: { id: 75, status: "running", done: 25, total: 100, failed: 1, skipped: 2 }, stuck: [] };
export const resultsStuck: ResultsData = { execution: null, stuck: [{ account_id: "family-7f3c", account_label: "Family 7f3c", claimed_at: "2026-11-30T08:30:00+05:30" }] };
export const resultsOps: AdminMe = { id: "ops-alpha", name: "Alpha", email: "alpha@example.test", role: "ops", permissions: ["results.rebuild"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
export const resultsSupport: AdminMe = { ...resultsOps, role: "support", permissions: [] };
export const RESULTS_NOW = "2026-11-30T09:12:00+05:30";
