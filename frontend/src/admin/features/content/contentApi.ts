import { adminFetch } from "../../lib/adminApi";
import type { ContentKind, ContentVersion } from "../../lib/adminModulesTypes";
export interface ContentRow extends ContentVersion { label: string; version_label: string; effective_label: string; accepted_label: string }
export interface ContentData { rows: ContentRow[]; selected: ContentRow }
function hasText(row: ContentRow): boolean {
  const body = row.body;
  if (typeof body !== "object" || body === null || Array.isArray(body)) return false;
  const text = (body as { text?: unknown }).text;
  return typeof text === "string" && text.trim() !== "";
}
// Open on the row the owner most likely has to act on: a Vault consent waiting for
// approval or publication, never an empty placeholder when a worded row exists.
export function pickInitialRow(rows: ContentRow[]): ContentRow | null {
  return rows.find(row => row.key.startsWith("vault_") && (row.status === "draft" || row.status === "approved") && hasText(row))
    ?? rows.find(hasText) ?? rows[0] ?? null;
}
function requireReason(reason: string): void { if (!reason.trim()) throw new Error("Reason required"); }
export function fetchContent(kind: ContentKind = "consent"): Promise<ContentRow[]> { return adminFetch(`/content?kind=${encodeURIComponent(kind)}`); }
export async function createContent(body: { kind: ContentKind; key: string; body: ContentVersion["body"]; effective_from: string | null; reason: string }): Promise<ContentVersion> { requireReason(body.reason); return adminFetch("/content", { method: "POST", body: JSON.stringify(body) }); }
// Approve and publish return the updated row, labels included (backend ContentRowOut).
export async function publishContent(id: string, reason: string): Promise<ContentRow> { requireReason(reason); return adminFetch(`/content/${encodeURIComponent(id)}/publish`, { method: "POST", body: JSON.stringify({ reason }) }); }
export async function approveContent(id: string, reason: string): Promise<ContentRow> { requireReason(reason); return adminFetch(`/content/${encodeURIComponent(id)}/approve`, { method: "POST", body: JSON.stringify({ reason }) }); }
export async function testSend(id: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/content/${encodeURIComponent(id)}/test-send`, { method: "POST", body: JSON.stringify({ reason }) }); }
// fix/admin-rc7: creates any missing Vault consent drafts (backend POST /content/seed; never approves or publishes).
export function seedConsents(): Promise<{ created: string[] }> { return adminFetch("/content/seed", { method: "POST" }); }
