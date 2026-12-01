import { adminFetch } from "../../lib/adminApi";
export interface SourceRow {
  name: string; label: string; note: string; expected: string; seen_today: string;
  used_by: string; first_seen: string; emailed: string; action: "update" | "acknowledge" | null;
}
export function fetchSources(view = "changed"): Promise<SourceRow[]> { return adminFetch(`/sources?view=${encodeURIComponent(view)}`); }
export function acknowledgeSource(name: string, reason: string): Promise<void> { return adminFetch(`/sources/${encodeURIComponent(name)}/acknowledge`, { method: "POST", body: JSON.stringify({ reason }) }); }
export function checkSourcesNow(reason: string): Promise<{ execution_id: number }> { return adminFetch("/jobs/check-sources-daily/run", { method: "POST", body: JSON.stringify({ params: {}, dry_run: false, reason }) }); }
