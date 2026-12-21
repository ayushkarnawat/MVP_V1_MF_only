import type { AdminMe, RunRow, TodayPage } from "../../lib/adminTypes";
import { todayCopy } from "./todayCopy";

export const TODAY_NOW = "2026-11-30T03:42:00Z";
// The read API has not specified the display notes or the upcoming-only row yet.
export interface TodayRun extends Omit<RunRow, "started_at" | "status"> {
  started_at: string | null;
  status: RunRow["status"] | "scheduled";
  started_text: string; outcome_text: string; notes: string;
}
export interface TodayFixture extends Omit<TodayPage, "recent_runs"> { recent_runs: TodayRun[] }
export const todayAttention: TodayFixture = {
  generated_at: TODAY_NOW,
  tiles: [
    { key: "jobs", label: "Jobs today", value: "11 of 12", tone: "neg", note: "1 failed: filings-book-value" },
    { key: "sources", label: "Outside sources", value: "82 of 84", tone: "warn", note: "2 changed since yesterday" },
    { key: "factsheets", label: "Factsheets, Nov", value: "46 of 56", tone: "warn", note: "9 by-hand houses due · 1 late" },
    { key: "mfcentral", label: "MF Central hits", value: "3,184", tone: "neutral", note: "of 12,500 this contract year (25%)" },
    { key: "email", label: "Emails sent, 24 h", value: "1,206", tone: "pos", note: "0 bounced · 0 complaints" },
  ],
  needs_a_person: { count: 4, lines: [
    { kind_label: "Failed job", tone: "neg", text: "filings-book-value stopped: moved_to:www.nseindia.in", link_label: "Data pipelines →", link: "/admin/pipelines" },
    { kind_label: "Source moved", tone: "warn", text: "KFintech SOA request page answers 404 since 05:15", link_label: "Source checks →", link: "/admin/sources" },
    { kind_label: "By hand", tone: "warn", text: "9 fund houses' November factsheets are due (ICICI, Kotak, HDFC…)", link_label: "Due list →", link: "/admin/pipelines" },
    { kind_label: "Review", tone: "info", text: "Tax rules 2026-27 v2 waits for the CA's approval", link_label: "Rules & settings →", link: "/admin/settings" },
  ] },
  data_this_month: [
    { label: "Factsheets (fund managers)", value_text: "46 / 56", pct: 82, tone: "primary" },
    { label: "Portfolio disclosures", value_text: "51 / 56", pct: 91, tone: "primary" },
    { label: "NAV, daily", value_text: "Today 07:40", pct: 100, tone: "primary" },
    { label: "SEBI registers (weekly)", value_text: "Synced Sun 28 Nov", pct: 100, tone: "primary" },
    { label: "Escalation directory", value_text: "212 rows · 9 to verify", pct: 96, tone: "warn" },
  ],
  recent_runs: [
    { id: 1, job: "nav-daily", started_at: "2026-11-30T02:00:00Z", ended_at: "2026-11-30T02:04:12Z", status: "ok", took_seconds: 252, counts: { navs: 14812 }, warnings: [], triggered_by: "cron", started_text: "07:30", outcome_text: "OK", notes: "14,812 NAVs" },
    { id: 2, job: "source-check-daily", started_at: "2026-11-29T23:45:00Z", ended_at: "2026-11-29T23:45:38Z", status: "attention", took_seconds: 38, counts: { changed: 2 }, warnings: [], triggered_by: "cron", started_text: "05:15", outcome_text: "Attention", notes: "2 changed · email sent once" },
    { id: 3, job: "portfolio-disclosures-daily", started_at: "2026-11-30T00:30:00Z", ended_at: "2026-11-30T00:41:00Z", status: "ok", took_seconds: 660, counts: { files: 3 }, warnings: [], triggered_by: "cron", started_text: "06:00", outcome_text: "OK", notes: "3 new monthly files" },
    { id: 4, job: "filings-book-value", started_at: "2026-11-28T23:00:00Z", ended_at: "2026-11-28T23:00:02Z", status: "failed", took_seconds: 2, counts: {}, warnings: [], triggered_by: "cron", started_text: "Sun 04:30", outcome_text: "Failed", notes: "HTTP 301 → www.nseindia.in" },
    { id: 5, job: "monthly-reminder-email", started_at: null, ended_at: null, status: "scheduled", took_seconds: null, counts: {}, warnings: [], triggered_by: "cron", started_text: "—", outcome_text: "Next: 10 Dec", notes: "Due list: 318 accounts" },
  ],
};
export const todayQuiet: TodayFixture = {
  ...todayAttention,
  tiles: todayAttention.tiles.map(tile => ({ ...tile, tone: "pos", note: "", value: tile.key === "jobs" ? "12 of 12" : tile.key === "sources" ? "84 of 84" : tile.key === "factsheets" ? "56 of 56" : tile.value })),
  needs_a_person: { count: 0, lines: [] },
  data_this_month: todayAttention.data_this_month.map((bar, index) => ({ ...bar, pct: 100, tone: "primary", value_text: index < 2 ? "56 / 56" : index === 4 ? todayCopy.NEW_directoryQuiet : bar.value_text })),
  recent_runs: todayAttention.recent_runs.filter(run => run.status !== "failed" && run.status !== "attention"),
};
export const todayProviderFailed: TodayFixture = {
  ...todayAttention,
  tiles: todayAttention.tiles.map(tile => tile.key === "sources" ? { ...tile, value: "—", tone: "warn", note: todayCopy.NEW_couldNotRead } : tile),
  needs_a_person: { count: 4, lines: todayAttention.needs_a_person.lines.map(line => line.kind_label === "Source moved" ? { ...line, text: todayCopy.NEW_couldNotRead } : line) },
};
export const meOwner: AdminMe = {
  id: "admin-alpha", name: "Ayush K.", email: "alpha@example.test", role: "owner",
  permissions: ["today.view", "system.view", "jobs.view", "jobs.run", "results.rebuild", "pipelines.run", "dataquality.run", "settings.draft", "settings.approve", "taxrules.draft", "taxrules.activate", "refdata.edit", "refdata.taxclass", "flags.edit_staging", "flags.edit_production", "users.support", "privacy.manage", "admins.manage", "audit.view", "audit.export"],
  environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true },
};
export const meSupport: AdminMe = {
  ...meOwner, id: "admin-beacon", name: "S. M.", email: "beacon@example.test", role: "support",
  permissions: ["today.view", "system.view", "jobs.view", "users.support", "privacy.manage", "breakglass.request"],
  features: { mfcentral: false },
};
