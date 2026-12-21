import { adminFetch } from "../../lib/adminApi";
import type { AdminMe, TodayTile } from "../../lib/adminTypes";
import type { BannerRecord, EmailLogRow, SetBannerBody } from "../../lib/adminModulesTypes";
import { formatStamp } from "../../lib/istTime";
import { emailCopy as copy } from "./emailCopy";
export interface EmailRow extends EmailLogRow { at_label: string; action_label: string }
export interface EmailData { tiles: TodayTile[]; rows: EmailRow[] }
export type EmailAdmin = AdminMe;

// Backend shapes: GET /email/tiles (services/admin/email_admin.EmailTiles) and GET /email/log rows.
interface BackendTiles { sent: number; delivered: number; bounced: number; bounced_pct: string }
interface BackendLogRow { at: string; to_masked: string; email_label: string; came_back: boolean }

function requireReason(reason: string): void { if (!reason.trim()) throw new Error("Reason required"); }
// Indian digit grouping without Intl: 841200 -> "8,41,200".
function grouped(value: number): string {
  const digits = String(Math.trunc(Math.abs(value)));
  const last3 = digits.slice(-3);
  const head = digits.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `${value < 0 ? "-" : ""}${head ? `${head},` : ""}${last3}`;
}
// The backend reports only sent and bounced counts (30 days); complaint and suppression
// tiles have no backend source yet, so they are not shown.
export async function fetchEmailTiles(): Promise<TodayTile[]> {
  const tiles = await adminFetch<BackendTiles>("/email/tiles");
  return [
    { key: "sent", label: copy.tileLabels[0], value: grouped(tiles.sent), tone: "neutral", note: copy.tileNotes[0] },
    { key: "bounced", label: copy.tileLabels[1], value: grouped(tiles.bounced), tone: tiles.bounced > 0 ? "warn" : "neutral", note: `${tiles.bounced_pct}%` },
  ];
}
export async function fetchEmailLog(cursor?: string, status?: "sent"): Promise<EmailRow[]> {
  const parts: string[] = [];
  if (cursor) parts.push(`cursor=${encodeURIComponent(cursor)}`);
  if (status) parts.push(`status=${encodeURIComponent(status)}`);
  const query = parts.length > 0 ? `?${parts.join("&")}` : "";
  const rows = await adminFetch<BackendLogRow[]>(`/email/log${query}`);
  return rows.map(row => ({
    at: row.at, at_label: formatStamp(row.at), to_masked: row.to_masked, email_label: row.email_label,
    came_back: row.came_back ? copy.NEW_cameBack : copy.NEW_sent, action_label: "",
  }));
}
// NOTE: the backend has no route that adds a suppression (only GET /email/suppressions),
// so this call is refused (405) until one is built. Left in place, reported to the owner.
export async function suppressEmail(email: string, reason: string): Promise<void> { requireReason(reason); return adminFetch("/email/suppressions", { method: "POST", body: JSON.stringify({ email, reason }) }); }
// fix/admin-rc6: the backend answers {"id"} only and refuses an empty end date ("" is not a datetime;
// leaving it out means "until ended"). The saved record is rebuilt from what was sent so the editor
// reopens with the text, tone and dates instead of blanks.
export async function setBanner(body: SetBannerBody): Promise<BannerRecord> {
  requireReason(body.reason);
  const sent = { ...body, ends_at: body.ends_at ? body.ends_at : null };
  const saved = await adminFetch<{ id: string }>("/email/banner", { method: "POST", body: JSON.stringify(sent) });
  return { id: saved.id, text: body.text, tone: body.tone, starts_at: body.starts_at, ends_at: body.ends_at ?? "",
    created_by: "", ended_at: null };
}
export async function endBanner(id: string, reason: string): Promise<void> { requireReason(reason); return adminFetch(`/email/banner/${encodeURIComponent(id)}/end`, { method: "POST", body: JSON.stringify({ reason }) }); }
