import { adminFetch } from "../../lib/adminApi";
import { formatStamp } from "../../lib/istTime";

/** What GET /admin/api/sources sends (backend services/admin/sources_admin.py SourceRow). */
export interface WireSourceRow {
  name: string;
  expected_host: string;
  used_by: string;
  users_sent_here: boolean;
  state: "ok" | "changed" | "known" | "pending";
  reason: string | null;
  last_host: string | null;
  last_status: number | null;
  first_seen_at: string | null;
  last_checked_at: string | null;
  last_emailed_at: string | null;
  known_block: string | null;
}

/** One table row as the page draws it. */
export interface SourceRow {
  name: string; label: string; note: string; expected: string; seen_today: string;
  used_by: string; first_seen: string; emailed: string; action: "update" | "acknowledge" | null;
  state?: WireSourceRow["state"]; users_sent_here?: boolean;
}

export type SourceView = "changed" | "all" | "user-facing" | "known";

function seenText(row: WireSourceRow): string {
  if (row.state === "pending" || row.last_checked_at === null) return "Not checked yet";
  if (row.state === "ok") return "Same";
  const status = row.last_status !== null ? String(row.last_status) : "";
  const moved = row.last_host && row.last_host !== row.expected_host ? `→ ${row.last_host}` : "";
  const seen = [status, moved].filter(Boolean).join(" ") || row.reason || "Changed";
  return row.state === "known" ? `${seen} · known` : seen;
}

export function toSourceRow(row: WireSourceRow): SourceRow {
  const notes = [row.users_sent_here ? "User-facing" : "", row.reason ?? "", row.known_block ?? ""].filter(Boolean);
  return {
    name: row.name,
    label: row.name,
    note: Array.from(new Set(notes)).join(" · "),
    expected: row.expected_host,
    seen_today: seenText(row),
    used_by: row.used_by,
    first_seen: row.first_seen_at ? formatStamp(row.first_seen_at) : "—",
    emailed: row.last_emailed_at ? formatStamp(row.last_emailed_at) : "—",
    action: row.state === "changed" ? "acknowledge" : null,
    state: row.state,
    users_sent_here: row.users_sent_here,
  };
}

export function rowsForView(rows: SourceRow[], view: SourceView): SourceRow[] {
  if (view === "all") return rows;
  if (view === "user-facing") return rows.filter((row) => row.users_sent_here);
  return rows.filter((row) => row.state === view);
}

/** Every source once (the backend's "all" view); the page filters the tabs itself so the counts agree. */
export async function fetchSources(): Promise<SourceRow[]> {
  const rows = await adminFetch<WireSourceRow[]>("/sources?view=all");
  return (Array.isArray(rows) ? rows : []).map(toSourceRow);
}
export function acknowledgeSource(name: string, reason: string): Promise<void> { return adminFetch(`/sources/${encodeURIComponent(name)}/acknowledge`, { method: "POST", body: JSON.stringify({ reason }) }); }
export function checkSourcesNow(reason: string): Promise<{ execution_id: number }> { return adminFetch("/jobs/check-sources-daily/run", { method: "POST", body: JSON.stringify({ params: {}, dry_run: false, reason }) }); }
