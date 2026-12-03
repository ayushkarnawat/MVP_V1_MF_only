import { AdminAuthError, AdminPermissionError, adminFetch } from "../../lib/adminApi";
import type { EraseBody, LogPrivacyBody, PrivacyRequest } from "../../lib/adminModulesTypes";
export interface PrivacyRow extends PrivacyRequest { received_label: string; kind_label: string; due_label: string; status_label: string; action_label: string }
function requireReason(reason: string): void { if (!reason.trim()) throw new Error("Reason required"); }
export function fetchPrivacy(): Promise<PrivacyRow[]> { return adminFetch("/privacy"); }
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
