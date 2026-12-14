import { AdminAuthError, AdminPermissionError, adminFetch } from "../../lib/adminApi";
import type { EraseBody, LogPrivacyBody, PrivacyRequest } from "../../lib/adminModulesTypes";
import { asUtc, formatStamp } from "../../lib/istTime";
export interface PrivacyRow extends PrivacyRequest { received_label: string; kind_label: string; due_label: string; status_label: string; action_label: string }
function requireReason(reason: string): void { if (!reason.trim()) throw new Error("Reason required"); }

/** What GET /admin/api/privacy sends (backend services/admin/privacy.py RequestView): no labels and no record. */
export type WirePrivacyRequest = Omit<PrivacyRequest, "record">;

const KIND_LABELS: Record<string, string> = { access: "Access", correction: "Correction", erasure: "Erasure",
  consent_withdrawal: "Consent withdrawal", grievance: "Grievance" };
const STATUS_LABELS: Record<string, string> = { open: "Open", export_ready: "Export ready to send", in_grace: "In 30-day grace",
  done: "Done", rejected: "Rejected" };
const DAY = 86_400_000;

// fix/admin-rc6: the table read received_label/kind_label/due_label/status_label/action_label/record,
// none of which the backend sends, so every column but Account was blank. They are built here.
export function toPrivacyRow(wire: WirePrivacyRequest | PrivacyRequest, nowIso = new Date().toISOString()): PrivacyRow {
  const closed = wire.status === "done" || wire.status === "rejected";
  const days = Math.ceil((Date.parse(asUtc(wire.due_at)) - Date.parse(asUtc(nowIso))) / DAY);
  const kind = KIND_LABELS[wire.kind] ?? wire.kind;
  const detail = wire.detail && wire.detail.toLowerCase() !== kind.toLowerCase() ? `: ${wire.detail}` : "";
  return {
    ...wire,
    record: "record" in wire && wire.record ? wire.record : { kind: wire.kind, detail: wire.detail, received_at: wire.received_at,
      due_at: wire.due_at, status: wire.status, closed_at: wire.closed_at, logged_by: wire.logged_by ?? null, approved_by: wire.approved_by ?? null },
    received_label: formatStamp(wire.received_at).split(" ").slice(0, 2).join(" "),
    kind_label: `${kind}${detail}`,
    due_label: closed ? "—" : days < 0 ? `overdue by ${-days} day${days === -1 ? "" : "s"}` : days === 0 ? "today" : `in ${days} day${days === 1 ? "" : "s"}`,
    status_label: STATUS_LABELS[wire.status] ?? wire.status,
    action_label: wire.status === "export_ready" ? "Download export" : closed ? "Record" : "Open",
  };
}
export async function fetchPrivacy(): Promise<PrivacyRow[]> {
  const rows = await adminFetch<WirePrivacyRequest[]>("/privacy");
  return (Array.isArray(rows) ? rows : []).map((row) => toPrivacyRow(row));
}
export async function logPrivacyRequest(body: LogPrivacyBody): Promise<PrivacyRequest> { requireReason(body.reason); return adminFetch("/privacy", { method: "POST", body: JSON.stringify(body) }); }
export async function eraseRequest(id: string, body: EraseBody): Promise<void> { requireReason(body.reason); return adminFetch(`/privacy/${encodeURIComponent(id)}/erase`, { method: "POST", body: JSON.stringify(body) }); }
export async function closeRequest(id: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/privacy/${encodeURIComponent(id)}/close`, { method: "POST", body: JSON.stringify({ reason }) }); }
export async function approveExport(id: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/privacy/${encodeURIComponent(id)}/approve-download`, { method: "POST", body: JSON.stringify({ reason }) }); }
export async function exportRequest(id: string, reason: string): Promise<Blob> {
  requireReason(reason);
  const response = await fetch(`/admin/api/privacy/${encodeURIComponent(id)}/export.zip`, { credentials: "same-origin", cache: "no-store", headers: { Accept: "application/zip", "X-Admin-Reason": reason } });
  if (response.status === 401) throw new AdminAuthError("Admin session ended"); if (response.status === 403) throw new AdminPermissionError("Admin permission denied");
  if (!response.ok) throw new Error(`Admin request failed (${response.status})`); return response.blob();
}
