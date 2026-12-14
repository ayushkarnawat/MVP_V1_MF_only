import { adminFetch } from "../../lib/adminApi";
import type { RebuildBody, RebuildStarted } from "../../lib/adminModulesTypes";
export interface ResultsData {
  execution: { id: number; status: "running" | "ok"; done: number; total: number; failed: number; skipped: number } | null;
  stuck: { account_id: string; account_label: string; claimed_at: string }[];
}
import type { RunRow } from "../../lib/adminTypes";
import { formatStamp } from "../../lib/istTime";

/** What GET /admin/api/results sends (backend api/admin/results.py): recent rebuild runs and stuck claims. */
export interface WireResults {
  runs: RunRow[];
  stuck: { account_id: string; account_label: string; started_at: string }[];
}

const count = (value: string | number | undefined) => (typeof value === "number" ? value : Number(value ?? 0) || 0);

// fix/admin-rc6: the backend sends {runs, stuck[].started_at}; the page read `execution` and
// `claimed_at`, so the progress card never showed and the stuck table's time column was blank.
// The newest rebuild run supplies the progress; its counts are done/failed/skipped (no total
// while it runs, so the bar fills only when the run has ended).
export function toResultsData(wire: WireResults): ResultsData {
  const latest = (wire.runs ?? [])[0];
  const execution = latest
    ? (() => {
        const done = count(latest.counts.done), failed = count(latest.counts.failed), skipped = count(latest.counts.skipped);
        const running = latest.status === "running";
        return { id: latest.id, status: running ? "running" as const : "ok" as const, done, failed, skipped,
          total: running ? 0 : done + failed + skipped };
      })()
    : null;
  return { execution, stuck: (wire.stuck ?? []).map((item) => ({ account_id: item.account_id, account_label: item.account_label,
    claimed_at: formatStamp(item.started_at) })) };
}
export async function fetchResults(): Promise<ResultsData> { return toResultsData(await adminFetch<WireResults>("/results")); }
export function rebuildResults(body: RebuildBody): Promise<RebuildStarted> { return adminFetch("/results/rebuild", { method: "POST", body: JSON.stringify(body) }); }
export function releaseStuck(accountId: string, reason: string): Promise<void> { return adminFetch(`/results/stuck/${encodeURIComponent(accountId)}/release`, { method: "POST", body: JSON.stringify({ reason }) }); }
