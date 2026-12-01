import { adminFetch } from "../../lib/adminApi";
import type { RebuildBody, RebuildStarted } from "../../lib/adminModulesTypes";
export interface ResultsData {
  execution: { id: number; status: "running" | "ok"; done: number; total: number; failed: number; skipped: number } | null;
  stuck: { account_id: string; account_label: string; claimed_at: string }[];
}
export function fetchResults(): Promise<ResultsData> { return adminFetch("/results"); }
export function rebuildResults(body: RebuildBody): Promise<RebuildStarted> { return adminFetch("/results/rebuild", { method: "POST", body: JSON.stringify(body) }); }
export function releaseStuck(accountId: string, reason: string): Promise<void> { return adminFetch(`/results/stuck/${encodeURIComponent(accountId)}/release`, { method: "POST", body: JSON.stringify({ reason }) }); }
