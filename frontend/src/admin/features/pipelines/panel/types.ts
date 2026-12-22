/** Data shapes of the AMC pipelines page and the Collector. Frozen 22 Dec 2026.
 * Same names and values as backend/app/schemas/pipelines.py; contracts.test.ts checks the shared fixtures. */
export type Kind = "holdings" | "factsheet";
export type Source = "extension" | "admin_collect" | "admin_drop";
export type AlertKind = "refused" | "no_file_found" | "date_not_readable" | "could_not_read" | "weights_do_not_add_up" | "due_by_hand";
export type DueStatus = "due" | "late" | "auto_failed" | "needs_look" | "saved";
export type FileResult = "received" | "ok" | "wrong_month" | "wrong_house" | "no_table" | "unreadable";
export type IntakeStatus = "open" | "checking" | "ready" | "needs_look" | "saved" | "removed" | "cancelled";
export type DateFrom = "sheet" | "file_name";
export type Blocker = "wrong_house" | "wrong_month" | "date_from_file_name" | "unreadable" | "few_matched" | "weight_failure" | "replaces_other_source";

export interface DueItem {
  kind: Kind;
  amc_name: string;
  short_name: string;
  by_hand: boolean;
  status: DueStatus;
  /** Files or funds that need a look. */
  problem_count: number;
  /** Month end, YYYY-MM-DD. */
  newest_period: string | null;
  /** Empty for automatic houses. */
  last_month_files: string[];
  page_url: string;
  allowed_hosts: string[];
  hint: { pick: string; avoid: string | null };
  held_by_users: number;
  failure: AlertKind | null;
  intake_id: number | null;
  /** The newest save of this house, this month or an earlier one. */
  saved_at: string | null;
}

export interface DueList {
  period: string;
  environment: "staging" | "production";
  auto_save: boolean;
  total: number;
  done: number;
  needs_look: number;
  to_do: number;
  items: DueItem[];
}

export interface IntakeFile {
  name: string;
  sha256: string;
  size: number;
  page_url: string | null;
  received_at: string;
  device_id: string | null;
  /** File name without dates and extension, for the checklist. */
  label: string;
  date_found: string | null;
  date_from: DateFrom | null;
  result: FileResult;
  reason: string | null;
  other_house: string | null;
}

export interface CheckResult {
  checked_at: string;
  matched: number;
  last_month_matched: number | null;
  date_found: string | null;
  date_from: DateFrom | null;
  /** Totals are percentages as text with one decimal. */
  weight_failures: { scheme: string; our_total: string; file_total: string | null; is_new: boolean }[];
  sheets: { file: string; sheet: string; scheme: string | null; rows: number; our_total: string | null }[];
  unmatched: { file: string; sheet: string }[];
  can_auto_save: boolean;
  blockers: Blocker[];
}

export interface Intake {
  id: number;
  kind: Kind;
  amc_name: string;
  short_name: string;
  period: string;
  source: Source;
  status: IntakeStatus;
  /** Another check or save holds the worker. */
  waiting: boolean;
  error: "check_stopped" | null;
  files: IntakeFile[];
  expected_labels: string[];
  missing_labels: string[];
  result: CheckResult | null;
  created_by_name: string;
  created_at: string;
  saved_at: string | null;
  /** Null with saved_at set: saved by the rules. */
  saved_by_name: string | null;
  saved_count: number | null;
  removed_at: string | null;
  removed_reason: string | null;
}

export interface UploadResult {
  duplicate: boolean;
  file: IntakeFile;
  intake: Intake;
}

export interface CollectorDevice {
  id: string;
  name: string;
  connected_at: string;
  last_used_at: string | null;
  files_this_month: number;
  expires_at: string;
  revoked_at: string | null;
}

/** Known to the browser only; the server never sends these. */
export interface PanelUpload {
  name: string;
  label: string;
  pct: number;
}
export interface LocalNote {
  kind: "duplicate" | "not_from_site" | "too_large" | "wrong_type" | "send_failed";
  name: string;
  /** Only with "duplicate": the label of the file we already have. */
  label?: string;
}
