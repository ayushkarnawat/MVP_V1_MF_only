export type FreshnessStatus = "up_to_date" | "due_soon" | "outdated" | "no_statements";
export type Route = "upload_cas" | "fetch_mfcentral";
export interface FreshnessRow {
  member_id: string; name: string; relation: string; status: FreshnessStatus;
  days: number | null; last_date: string | null; source: "cas" | "mfcentral" | null;
  detail: "detailed" | "summary" | null; next_due: string | null;
  sources: { source: "cas" | "mfcentral"; covered_to: string; detail: "detailed" | "summary" | null }[];
  last_route: Route | null; routes: Route[]; note: "wait_until" | "paused" | "not_responding" | null;
  wait_until: string | null; fetched_at: string | null; reminders_on: boolean;
}
export interface FreshnessResponse {
  as_of: string; amber_days: number; red_days: number; mfc_live: boolean; rows: FreshnessRow[];
}
export interface FreshnessState {
  data: FreshnessResponse | null; status: "loading" | "ready" | "error"; reload(): void;
}
export interface ChangeSummary {
  member_id: string; member_name: string; statement_to: string | null; replaces_to: string | null;
  new_transactions: number;
  breakdown: { sip_instalments: number; purchases: number; redemptions: number; switches: number; other: number };
  new_funds: string[]; new_folios: number; value_change: string | null;
  missing_folios: { folio_masked: string; fund_name: string; last_seen_as_of: string | null }[];
}
