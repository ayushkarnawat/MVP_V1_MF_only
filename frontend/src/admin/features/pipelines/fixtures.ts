import type { AdminMe } from "../../lib/adminTypes";
import type { DueListData, IntakePreview } from "./pipelinesApi";
export const dueListMockup: DueListData = { period: "2026-11-30", rows: [
  { fund_house: "ICICI Prudential", what: "Factsheet (managers)", usual_day: "5th", status: "Due", last_done: "Oct · by Ops (N.R.)", note: "", source_url: "https://example.test/icici" },
  { fund_house: "Kotak Mahindra", what: "Factsheet (managers)", usual_day: "4th", status: "Late", last_done: "Oct · by Ops (N.R.)", note: "", source_url: "https://example.test/kotak" },
  { fund_house: "HDFC", what: "Factsheet + passive file", usual_day: "6th", status: "Due", last_done: "Oct · by Owner", note: "Blocks our server", source_url: "https://example.test/hdfc" },
  { fund_house: "Axis", what: "Factsheet (managers)", usual_day: "7th", status: "Due", last_done: "Oct", note: "", source_url: "https://example.test/axis" },
  { fund_house: "Bandhan", what: "Factsheet (managers)", usual_day: "8th", status: "Not yet published", last_done: "Oct", note: "", source_url: "https://example.test/bandhan" },
  { fund_house: "Invesco", what: "Factsheet (managers)", usual_day: "10th", status: "Not yet published", last_done: "Oct", note: "", source_url: "https://example.test/invesco" },
  { fund_house: "WhiteOak", what: "Factsheet (managers)", usual_day: "9th", status: "Not yet published", last_done: "Oct", note: "", source_url: "https://example.test/whiteoak" },
  { fund_house: "ITI", what: "Factsheet (managers)", usual_day: "10th", status: "Not yet published", last_done: "Oct", note: "", source_url: "https://example.test/iti" },
  { fund_house: "JM Financial", what: "Factsheet (managers)", usual_day: "7th", status: "Due", last_done: "Oct", note: "406 from our server", source_url: "https://example.test/jm" },
] };
export const intakeDryRun: IntakePreview = {
  id: "intake-icici", filename: "ICICI factsheet Nov 2026.pdf", fund_house: "ICICI Prudential", period: "2026-11-30", period_label: "November 2026", status: "dry_run_ok", committed_at: null,
  counts: { schemes: 61, manager_changes: 2, new_schemes: 1, unmatched: 0 },
  files: [
    { id: "intake-icici", name: "ICICI factsheet Nov 2026.pdf", label: "ICICI Prudential · Nov 2026", status_label: "Dry run OK" },
    { id: "intake-kotak", name: "kotak-portfolio-oct.xlsx", label: "Kotak · Oct 2026", status_label: "Same as last month?" },
    { id: "intake-hdfc", name: "hdfc-passive.zip", label: "HDFC · Nov 2026", status_label: "Reading…" },
  ], rows: [
    { scheme: "ICICI Pru Bluechip", before: "Anish T., Vaibhav D.", after: "Anish T., Vaibhav D.", change: "Same" },
    { scheme: "ICICI Pru Value Discovery", before: "Sankaran N., Dharmesh K.", after: "Sankaran N., Mittul K.", change: "Manager changed" },
    { scheme: "ICICI Pru Technology", before: "Vaibhav D.", after: "Sharmila D.", change: "Manager changed" },
    { scheme: "ICICI Pru Nifty 500 Momentum", before: "—", after: "Nishit P.", change: "New scheme" },
    { scheme: "… 57 more", before: "", after: "", change: "Same" },
  ],
};
export const intakeNeedsChoice: IntakePreview = { ...intakeDryRun, id: "intake-kotak", filename: "kotak-portfolio-oct.xlsx", fund_house: "Kotak", period: "2026-10-31", period_label: "October 2026", status: "needs_choice", rows: [] };
export const pipelinesOps: AdminMe = { id: "ops-alpha", name: "Alpha", email: "alpha@example.test", role: "ops", permissions: ["pipelines.run"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
export const pipelinesSupport: AdminMe = { ...pipelinesOps, role: "support", permissions: [] };
export const PIPELINES_NOW = "2026-11-30T09:12:00+05:30";
