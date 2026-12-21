import { adminFetch } from "../../lib/adminApi";
import type { AdminListRow, AdminRole } from "../../lib/adminTypes";
import { adminsCopy } from "./adminsCopy";

export interface InviteAdminBody { email: string; name: string; role: AdminRole; reason: string }
async function write<T extends { reason: string }>(path: string, body: T, method: "POST" | "DELETE" = "POST"): Promise<void> {
  const reason = body.reason.trim();
  if (!reason) throw new Error(adminsCopy.NEW_reasonRequired);
  await adminFetch<unknown>(path, { method, body: JSON.stringify({ ...body, reason }) });
}
export function fetchAdmins(): Promise<AdminListRow[]> { return adminFetch<AdminListRow[]>("/admins"); }
export function inviteAdmin(body: InviteAdminBody): Promise<void> { return write("/admins", body); }
export function changeRole(id: string, role: AdminRole, reason: string): Promise<void> {
  return write(`/admins/${encodeURIComponent(id)}/role`, { role, reason });
}
export function deactivate(id: string, reason: string): Promise<void> {
  return write(`/admins/${encodeURIComponent(id)}/deactivate`, { reason });
}
export function resetSecondFactor(id: string, reason: string): Promise<void> {
  return write(`/admins/${encodeURIComponent(id)}/reset-second-factor`, { reason });
}
export function endSession(sessionId: string, reason: string): Promise<void> {
  return write(`/admins/sessions/${encodeURIComponent(sessionId)}`, { reason }, "DELETE");
}
