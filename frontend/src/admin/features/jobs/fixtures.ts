import type { AdminMe, JobRow, JobsResponse, RunRow } from "../../lib/adminTypes";
import type { JobParameter } from "./jobsApi";
import { jobsCopy } from "./jobsCopy";

export const JOBS_NOW = "2026-11-30T03:42:00Z";
export interface JobFixture extends JobRow {
  last_run_text: string; took_text: string; next_text: string; warnings_text: string;
  actions: ("run" | "log" | "warnings" | "summary")[];
}
export interface JobsFixture extends JobsResponse { rows: JobFixture[] }
export const jobsMockup: JobsFixture = {
  summary: { runs_today: 41, failed: 1, warnings: 3, missed: 1 },
  rows: [
    { job: "nav-daily", group: "nav-daily", display_name: "nav-daily", schedule_text: "06:00, 10:30, 14:00", last_run_at: "2026-11-30T05:00:00Z", took_seconds: 240, status: "ok", warnings: [], next_at: "2026-11-30T08:30:00Z", can_run_now: true, has_dry_run: true, last_run_text: "Today 10:30", took_text: "4 min", next_text: "14:00", warnings_text: "—", actions: ["run"] },
    { job: "benchmark-daily", group: "benchmark-daily", display_name: "benchmark-daily", schedule_text: "06:00", last_run_at: "2026-11-29T00:30:00Z", took_seconds: null, status: "missed", warnings: [], next_at: "2026-12-01T00:30:00Z", can_run_now: true, has_dry_run: false, last_run_text: "Yesterday 06:00", took_text: "—", next_text: "Tomorrow 06:00", warnings_text: "—", actions: ["run"] },
    { job: "stock-fundamentals", group: "stock-fundamentals", display_name: "stock-fundamentals", schedule_text: "05:55", last_run_at: "2026-11-30T00:25:00Z", took_seconds: 120, status: "failed", warnings: [], next_at: "2026-12-01T00:25:00Z", can_run_now: true, has_dry_run: false, last_run_text: "Today 05:55", took_text: "2 min", next_text: "Tomorrow", warnings_text: "—", actions: ["log", "run"] },
    { job: "portfolio-disclosures", group: "portfolio-disclosures", display_name: "portfolio-disclosures", schedule_text: "05:45, days 1–20", last_run_at: "2026-11-30T00:15:00Z", took_seconds: 660, status: "attention", warnings: ["HDFC late", "JM 406", "ITI unreadable"], next_at: "2026-12-01T00:15:00Z", can_run_now: false, has_dry_run: false, last_run_text: "Today 05:45", took_text: "11 min", next_text: "Tomorrow", warnings_text: "3 · HDFC late, JM 406, ITI unreadable", actions: ["warnings"] },
    { job: "analytics-recompute-all", group: "analytics-recompute-all", display_name: "analytics-recompute-all", schedule_text: "06:30", last_run_at: "2026-11-30T01:00:00Z", took_seconds: 1080, status: "ok", warnings: [], next_at: "2026-12-01T01:00:00Z", can_run_now: false, has_dry_run: false, last_run_text: "Today 06:30", took_text: "18 min", next_text: "Tomorrow", warnings_text: "—", actions: ["summary"] },
    { job: "backup", group: "backup", display_name: "backup", schedule_text: "01:00", last_run_at: "2026-11-29T19:30:00Z", took_seconds: 360, status: "ok", warnings: [], next_at: "2026-11-30T19:30:00Z", can_run_now: false, has_dry_run: false, last_run_text: "Today 01:00", took_text: "6 min", next_text: "Tomorrow", warnings_text: "—", actions: ["log"] },
    { job: "fund-managers-monthly", group: "fund-managers-monthly", display_name: "fund-managers-monthly", schedule_text: "10th, 06:00", last_run_at: "2026-11-10T00:30:00Z", took_seconds: 540, status: "attention", warnings: ["Alpha late", "Beacon unreadable"], next_at: "2026-12-10T00:30:00Z", can_run_now: false, has_dry_run: false, last_run_text: "10 Nov", took_text: "9 min", next_text: "10 Dec", warnings_text: "2", actions: ["warnings"] },
  ],
  drift: { checked_at: "2026-11-30T03:30:00Z", ok: true, missing_in_crontab: [], extra_in_crontab: [], schedule_differs: [] },
};
export const jobsDrift: JobsFixture = { ...jobsMockup, drift: {
  checked_at: "2026-11-30T03:30:00Z", ok: false,
  missing_in_crontab: ["watch-missed-runs"], extra_in_crontab: ["obsolete-job"], schedule_differs: ["nav-daily"],
} };
export const jobsNotChecked: JobsFixture = { ...jobsMockup, drift: null };
export const runsMockup: { rows: RunRow[]; next: number | null } = { rows: [
  { id: 73, job: "stock-fundamentals", started_at: "2026-11-30T00:25:00Z", ended_at: "2026-11-30T00:27:00Z", status: "failed", took_seconds: 120, counts: {}, warnings: ["Source unavailable"], log_excerpt: "PAN [redacted]; token [redacted]; source unavailable", triggered_by: "cron" },
], next: null };
export const runNowConflict = { status: 409, detail: "already_running" } as const;
// Synthetic parameter schema only; no claim about a production job's catalogue.
export const runNowDryRun: { job: JobRow; parameters: Record<string, JobParameter> } = {
  job: { ...jobsMockup.rows[0], job: "fixture-job", display_name: "fixture-job", has_dry_run: true },
  parameters: {
    batch_size: { kind: "int", label: jobsCopy.NEW_batchSize, min: 1, max: 10, default: 1 },
    notify: { kind: "bool", label: jobsCopy.NEW_notify, default: false },
    source: { kind: "choice", label: jobsCopy.NEW_source, choices: [{ value: "alpha", label: jobsCopy.NEW_alpha }, { value: "beacon", label: jobsCopy.NEW_beacon }], default: "alpha" },
  },
};
export const jobsOwner: AdminMe = { id: "admin-alpha", name: "Alpha", email: "alpha@example.test", role: "owner", permissions: ["jobs.view", "jobs.run"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
export const jobsSupport: AdminMe = { ...jobsOwner, id: "admin-beacon", name: "Beacon", email: "beacon@example.test", role: "support", permissions: ["jobs.view"] };
