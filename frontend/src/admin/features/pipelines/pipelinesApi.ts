import { AdminAuthError, AdminPermissionError, adminFetch } from "../../lib/adminApi";
import type { JsonObject } from "../../lib/adminModulesTypes";
export interface DueRow { fund_house: string; what: string; usual_day: string; status: string; last_done: string; note: string; source_url: string }
export interface DueListData { period: string; rows: DueRow[] }
export interface IntakePreview {
  id: string; filename: string; fund_house: string; period: string; period_label: string;
  status: "received" | "needs_choice" | "dry_run_ok" | "committed" | "undone";
  committed_at: string | null; counts: { schemes: number; manager_changes: number; new_schemes: number; unmatched: number };
  rows: { scheme: string; before: string; after: string; change: string }[];
  files: { id: string; name: string; label: string; status_label: string }[];
}
export function fetchDueList(period: string): Promise<DueListData> { return adminFetch(`/pipelines/due?period=${encodeURIComponent(period)}`); }
export function fetchIntake(id: string): Promise<IntakePreview> { return adminFetch(`/pipelines/intake/${encodeURIComponent(id)}`); }
export function dryRunIntake(id: string): Promise<IntakePreview> { return adminFetch(`/pipelines/intake/${encodeURIComponent(id)}/dry-run`, { method: "POST" }); }
export function chooseIntake(id: string, body: { fund_house: string; period: string; reason: string }): Promise<IntakePreview> { return adminFetch(`/pipelines/intake/${encodeURIComponent(id)}/choose`, { method: "POST", body: JSON.stringify(body) }); }
export function commitIntake(id: string, reason: string): Promise<IntakePreview> { return adminFetch(`/pipelines/intake/${encodeURIComponent(id)}/commit`, { method: "POST", body: JSON.stringify({ reason }) }); }
export function undoIntake(id: string, reason: string): Promise<IntakePreview> { return adminFetch(`/pipelines/intake/${encodeURIComponent(id)}/undo`, { method: "POST", body: JSON.stringify({ reason }) }); }
export function rejectIntake(id: string, reason: string): Promise<void> { return adminFetch(`/pipelines/intake/${encodeURIComponent(id)}/reject`, { method: "POST", body: JSON.stringify({ reason }) }); }
export async function uploadIntake(files: File[]): Promise<JsonObject[]> {
  const body = new FormData(); for (const file of files) body.append("files", file);
  const response = await fetch("/admin/api/pipelines/intake", { method: "POST", body, credentials: "same-origin", cache: "no-store", headers: { Accept: "application/json" } });
  if (response.status === 401) throw new AdminAuthError("Admin session ended");
  if (response.status === 403) throw new AdminPermissionError("Admin permission denied");
  if (!response.ok) throw new Error(`Admin request failed (${response.status})`);
  return response.json();
}
