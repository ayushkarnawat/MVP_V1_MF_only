export type AdminRole = "owner" | "ops" | "support" | "reviewer";
export type SignInStage = "email" | "code";
export interface AdminMe {
  id: string; name: string; email: string; role: AdminRole; permissions: string[];
  environment: string; idle_seconds_left: number; session_seconds_left: number;
  features: { mfcentral: boolean };
  counts?: { radar?: number };
}
export type JobStatus = "running" | "ok" | "attention" | "failed" | "missed";
export interface JobRow {
  job: string; group: string; display_name: string; schedule_text: string;
  last_run_at: string | null; took_seconds: number | null; status: JobStatus;
  warnings: string[]; next_at: string | null; can_run_now: boolean; has_dry_run: boolean;
}
export interface JobsResponse {
  summary: { runs_today: number; failed: number; warnings: number; missed: number };
  rows: JobRow[];
  drift: { checked_at: string; ok: boolean; missing_in_crontab: string[]; extra_in_crontab: string[]; schedule_differs: string[] } | null;
}
export interface TodayTile { key: string; label: string; value: string; tone: "neutral" | "pos" | "warn" | "neg"; note: string }
export interface NeedLine { kind_label: string; tone: "warn" | "neg" | "info" | "muted"; text: string; link_label: string; link: string }
export interface DataBar { label: string; value_text: string; pct: number; tone: "primary" | "warn" }
export interface RunRow {
  id: number; job: string; started_at: string; ended_at: string | null; status: JobStatus;
  took_seconds: number | null; counts: Record<string, string | number>; warnings: string[];
  log_excerpt?: string; triggered_by: string;
}
export interface TodayPage {
  generated_at: string; tiles: TodayTile[]; needs_a_person: { lines: NeedLine[]; count: number };
  data_this_month: DataBar[]; recent_runs: RunRow[];
}
export interface AuditRow { id: number; at: string; who: string; role: AdminRole | null; module: string; action_text: string; before_after: string; reason: string }
export interface AdminListRow {
  id: string; email: string; name: string; role: AdminRole; status: "invited" | "active" | "deactivated";
  last_sign_in_at: string | null;
  sessions: { id: string; started: string; last_seen: string; ip_masked: string }[];
}
