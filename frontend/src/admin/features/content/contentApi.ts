import { adminFetch } from "../../lib/adminApi";
import type { ContentKind, ContentVersion } from "../../lib/adminModulesTypes";
export interface ContentRow extends ContentVersion { label: string; version_label: string; effective_label: string; accepted_label: string }
export interface ContentData { rows: ContentRow[]; selected: ContentRow }
function requireReason(reason: string): void { if (!reason.trim()) throw new Error("Reason required"); }
export function fetchContent(kind: ContentKind = "consent"): Promise<ContentRow[]> { return adminFetch(`/content?kind=${encodeURIComponent(kind)}`); }
export async function createContent(body: { kind: ContentKind; key: string; body: ContentVersion["body"]; effective_from: string | null; reason: string }): Promise<ContentVersion> { requireReason(body.reason); return adminFetch("/content", { method: "POST", body: JSON.stringify(body) }); }
export async function publishContent(id: string, reason: string): Promise<ContentVersion> { requireReason(reason); return adminFetch(`/content/${encodeURIComponent(id)}/publish`, { method: "POST", body: JSON.stringify({ reason }) }); }
export async function approveContent(id: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/content/${encodeURIComponent(id)}/approve`, { method: "POST", body: JSON.stringify({ reason }) }); }
export async function testSend(id: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/content/${encodeURIComponent(id)}/test-send`, { method: "POST", body: JSON.stringify({ reason }) }); }
