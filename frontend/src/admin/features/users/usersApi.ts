import { adminFetch } from "../../lib/adminApi";
import type { AdminNote, BreakglassRequestBody, Grant, MemberRoute, UserHit, JsonObject } from "../../lib/adminModulesTypes";
import { formatStamp } from "../../lib/istTime";
import { usersCopy } from "./usersCopy";
export interface UsersAccount {
  account_id: string; email_masked: string; phone_id: string; initials: string; status: string;
  query: string; facts: [string, string][]; problems: [string, string, string][];
  members: { name: string; route: MemberRoute }[];
  /** Which sign-in channel resend/unlock act on (the backend requires one). */
  channel?: "email" | "phone";
  notes?: AdminNote[];
}

/** What GET /admin/api/users/{id} sends (backend services/admin/users_admin.py AccountView). */
export interface WireAccountView {
  account_id: string; email_masked: string | null; phone_last4: string; id_short: string;
  account_label: string; phone_masked: string; created_at: string; pending_deletion: boolean;
  deletion_scheduled_at: string | null;
  members: { id: string; name: string; route: MemberRoute }[];
  imports: { id: string; member_id: string; route: string | null; status: string; uploaded_at: string; statement_to_date: string | null; error_code: string | null }[];
  consents: { action: string; purpose: string; document_type: string; document_version: string; at: string }[];
  emails: { kind: string; status: string; sent_at: string | null }[];
  signins: { method: string; created_at: string; last_active_at: string; expires_at: string }[];
  guard_locks: { channel: "email" | "phone"; attempts: number; last_at: string | null }[];
  notes: { id: string; note: string; by_admin_id: string; at: string }[];
}

const latest = <T,>(rows: T[], key: (row: T) => string | null): T | undefined =>
  [...rows].filter((row) => key(row)).sort((a, b) => String(key(b)).localeCompare(String(key(a))))[0];

// fix/admin-rc6: the page read facts/problems/status/initials, which the backend never sends, and
// crashed on `facts.map`. They are built here from the account view the backend does send.
export function toUsersAccount(wire: WireAccountView): UsersAccount {
  const labels = usersCopy.accountLabels;
  const lastImport = latest(wire.imports, (row) => row.uploaded_at);
  const lastSignin = latest(wire.signins, (row) => row.last_active_at);
  const lastConsent = latest(wire.consents, (row) => row.at);
  const memberName = new Map(wire.members.map((member) => [member.id, member.name]));
  const initialsFrom = (wire.members[0]?.name ?? wire.account_label).split(/\s+/).filter(Boolean).map((part) => part[0]).join("").slice(0, 2).toUpperCase();
  const facts: [string, string][] = [
    [labels[0], formatStamp(wire.created_at)],
    [labels[1], String(wire.members.length)],
    [labels[2], lastImport ? [formatStamp(lastImport.uploaded_at), lastImport.route, lastImport.status].filter(Boolean).join(" · ") : "—"],
    [labels[3], lastSignin ? formatStamp(lastSignin.last_active_at) : "—"],
    [labels[5], lastConsent ? `${wire.consents.length} · latest ${lastConsent.document_version}` : String(wire.consents.length)],
  ];
  const problems: [string, string, string][] = [
    ...wire.imports.filter((row) => row.error_code).map((row): [string, string, string] =>
      [formatStamp(row.uploaded_at), memberName.get(row.member_id) ?? "—", String(row.error_code)]),
    ...wire.guard_locks.map((row): [string, string, string] =>
      [row.last_at ? formatStamp(row.last_at) : "—", "—", `Sign-in by ${row.channel} locked after ${row.attempts} tries`]),
  ];
  return {
    account_id: wire.account_id,
    email_masked: wire.email_masked ?? wire.account_label,
    phone_id: `${wire.phone_masked} · ID ${wire.id_short}`,
    initials: initialsFrom || "?",
    status: wire.pending_deletion
      ? `In grace${wire.deletion_scheduled_at ? ` until ${formatStamp(wire.deletion_scheduled_at)}` : ""}`
      : "Active",
    query: "",
    facts,
    problems,
    members: wire.members.map(({ name, route }) => ({ name, route })),
    channel: wire.guard_locks[0]?.channel ?? (wire.email_masked ? "email" : "phone"),
    notes: wire.notes.map((note) => ({ account_id: wire.account_id, note: note.note, by_admin_id: note.by_admin_id, at: note.at })),
  };
}
export interface BreakglassState { ticket: string; reason: string; minutes: 30 | 120; request_id: string | null; waiting_owner: boolean }
function requireReason(reason: string): void { if (!reason.trim()) throw new Error("Reason required"); }
export async function searchUsers(query: string): Promise<UserHit[]> {
  const q = query.trim(); if (!q || /^[a-z]{5}\d{4}[a-z]$/i.test(q)) return [];
  return adminFetch(`/search?q=${encodeURIComponent(q)}`);
}
export async function fetchAccount(id: string): Promise<UsersAccount> { return toUsersAccount(await adminFetch<WireAccountView>(`/users/${encodeURIComponent(id)}`)); }
export type UserAction = "resend-code" | "unlock" | "request-deletion" | "restore-in-grace" | "reissue-undo-link";
// resend-code and unlock need the channel too (backend Destination body); the other actions take a reason only.
export async function userAction(id: string, action: UserAction, reason: string, channel?: "email" | "phone"): Promise<void> {
  requireReason(reason);
  const body = action === "resend-code" || action === "unlock" ? { reason, channel: channel ?? "email" } : { reason };
  return adminFetch(`/users/${encodeURIComponent(id)}/${action}`, { method: "POST", body: JSON.stringify(body) });
}
export async function addNote(id: string, note: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/users/${encodeURIComponent(id)}/notes`, { method: "POST", body: JSON.stringify({ note, reason }) }); }
export async function requestBreakglass(id: string, body: BreakglassRequestBody): Promise<string> {
  requireReason(body.reason); if (!body.ticket.trim()) throw new Error("Ticket required");
  return adminFetch(`/users/${encodeURIComponent(id)}/breakglass/request`, { method: "POST", body: JSON.stringify(body) });
}
// The backend checks the request belongs to this account, so the account id is part of the path.
export async function approveBreakglass(accountId: string, requestId: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/users/${encodeURIComponent(accountId)}/breakglass/${encodeURIComponent(requestId)}/approve`, { method: "POST", body: JSON.stringify({ reason }) }); }
export async function openBreakglass(id: string, reason: string): Promise<Grant> { requireReason(reason); return adminFetch(`/users/${encodeURIComponent(id)}/breakglass/open`, { method: "POST", body: JSON.stringify({ reason }) }); }
export function fetchBreakglassPortfolio(id: string): Promise<JsonObject> { return adminFetch(`/users/${encodeURIComponent(id)}/breakglass/portfolio`); }
