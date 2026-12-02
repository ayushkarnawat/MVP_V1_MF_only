import { adminFetch } from "../../lib/adminApi";
import type { AdminMe, TodayTile } from "../../lib/adminTypes";
import type { BannerRecord, EmailLogRow, SetBannerBody } from "../../lib/adminModulesTypes";
export interface EmailRow extends EmailLogRow { at_label: string; action_label: string }
export interface EmailData { tiles: TodayTile[]; rows: EmailRow[] }
export type EmailAdmin = AdminMe;
function requireReason(reason: string): void { if (!reason.trim()) throw new Error("Reason required"); }
export function fetchEmailTiles(): Promise<TodayTile[]> { return adminFetch("/email"); }
export function fetchEmailLog(cursor?: string): Promise<EmailRow[]> { return adminFetch(`/email/log${cursor ? `?cursor=${encodeURIComponent(cursor)}` : ""}`); }
export async function suppressEmail(email: string, reason: string): Promise<void> { requireReason(reason); return adminFetch("/email/suppressions", { method: "POST", body: JSON.stringify({ email, reason }) }); }
export async function setBanner(body: SetBannerBody): Promise<BannerRecord> { requireReason(body.reason); return adminFetch("/email/banner", { method: "POST", body: JSON.stringify(body) }); }
export async function endBanner(id: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/email/banner/${encodeURIComponent(id)}/end`, { method: "POST", body: JSON.stringify({ reason }) }); }
