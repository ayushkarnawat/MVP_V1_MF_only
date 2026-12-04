import { adminFetch } from "../../lib/adminApi";
import type { BreakglassRequestBody, Grant, MemberRoute, UserHit, JsonObject } from "../../lib/adminModulesTypes";
export interface UsersAccount {
  account_id: string; email_masked: string; phone_id: string; initials: string; status: string;
  query: string; facts: [string, string][]; problems: [string, string, string][];
  members: { name: string; route: MemberRoute }[];
}
export interface BreakglassState { ticket: string; reason: string; minutes: 30 | 120; request_id: string | null; waiting_owner: boolean }
function requireReason(reason: string): void { if (!reason.trim()) throw new Error("Reason required"); }
export async function searchUsers(query: string): Promise<UserHit[]> {
  const q = query.trim(); if (!q || /^[a-z]{5}\d{4}[a-z]$/i.test(q)) return [];
  return adminFetch(`/search?q=${encodeURIComponent(q)}`);
}
export function fetchAccount(id: string): Promise<UsersAccount> { return adminFetch(`/users/${encodeURIComponent(id)}`); }
export type UserAction = "resend-code" | "unlock" | "request-deletion" | "restore-in-grace" | "reissue-undo-link";
export async function userAction(id: string, action: UserAction, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/users/${encodeURIComponent(id)}/${action}`, { method: "POST", body: JSON.stringify({ reason }) }); }
export async function addNote(id: string, note: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/users/${encodeURIComponent(id)}/notes`, { method: "POST", body: JSON.stringify({ note, reason }) }); }
export async function requestBreakglass(id: string, body: BreakglassRequestBody): Promise<string> {
  requireReason(body.reason); if (!body.ticket.trim()) throw new Error("Ticket required");
  return adminFetch(`/users/${encodeURIComponent(id)}/breakglass/request`, { method: "POST", body: JSON.stringify(body) });
}
// The backend checks the request belongs to this account, so the account id is part of the path.
export async function approveBreakglass(accountId: string, requestId: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/users/${encodeURIComponent(accountId)}/breakglass/${encodeURIComponent(requestId)}/approve`, { method: "POST", body: JSON.stringify({ reason }) }); }
export async function openBreakglass(id: string, reason: string): Promise<Grant> { requireReason(reason); return adminFetch(`/users/${encodeURIComponent(id)}/breakglass/open`, { method: "POST", body: JSON.stringify({ reason }) }); }
export function fetchBreakglassPortfolio(id: string): Promise<JsonObject> { return adminFetch(`/users/${encodeURIComponent(id)}/breakglass/portfolio`); }
