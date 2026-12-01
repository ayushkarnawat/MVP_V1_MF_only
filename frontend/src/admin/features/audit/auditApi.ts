import { adminFetch } from "../../lib/adminApi";
import type { AuditRow } from "../../lib/adminTypes";

export interface AuditFilter { person?: string; module?: string; since?: string; until?: string; cursor?: string }
export interface AuditResponse { rows: AuditRow[]; total: number; next: string | null }
export interface ChainReport {
  ok: boolean; checked: number; first_bad_id: number | null; head_id: number | null; head_hash: string | null;
}
function query(filter: AuditFilter, includeCursor: boolean): string {
  const params = new URLSearchParams();
  for (const key of ["person", "module", "since", "until", "cursor"] as const) {
    const value = filter[key];
    if (value !== undefined && value !== "" && (key !== "cursor" || includeCursor)) params.set(key, value);
  }
  const encoded = params.toString();
  return encoded ? `?${encoded}` : "";
}
export function fetchAudit(filter: AuditFilter): Promise<AuditResponse> {
  return adminFetch<AuditResponse>(`/audit${query(filter, true)}`);
}
export function exportAuditCsvUrl(filter: AuditFilter): string {
  return `/admin/api/audit/export.csv${query(filter, false)}`;
}
export function verifyChain(): Promise<ChainReport> { return adminFetch<ChainReport>("/audit/verify"); }
