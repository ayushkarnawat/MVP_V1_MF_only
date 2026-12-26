import { adminFetch } from "../../lib/adminApi";
import { asUtc, formatClock, formatStamp } from "../../lib/istTime";
import { radarCopy as copy } from "./radarCopy";

export type RadarStatus = "new" | "not_relevant" | "noted" | "action" | "done";
export type RadarTab = "decision" | "action" | "ahead" | "all";

export interface RadarRow {
  id: number;
  title: string;
  source_label: string;
  published: string | null;
  matched: boolean;
  emailed: boolean;
  touches: string;
  date_found: string | null;
  status: RadarStatus;
  deadline: string | null;
  note: string | null;
}

export interface RadarAhead {
  date: string;
  what: string;
  comes_from: string;
  emails: string[];
}

export interface RadarList {
  today: string;
  checked_at: string | null;
  pages_ok: number;
  pages_total: number;
  tiles: {
    waiting: number;
    newest: string | null;
    next: { date: string; label: string } | null;
    action: number;
    published_this_month: number;
  };
  rows: RadarRow[];
  ahead: RadarAhead[];
  total: number;
  page: number;
  page_size: number;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function parseIsoDate(iso: string): { year: number; month: number; day: number } | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso.trim());
  if (!match) return null;
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  if (!year || month < 1 || month > 12 || day < 1 || day > 31) return null;
  return { year, month, day };
}

export function formatRadarDate(iso: string | null, withYear = true): string {
  if (!iso) return "";
  const parts = parseIsoDate(iso);
  if (!parts) return iso;
  const monthName = MONTHS[parts.month - 1];
  return withYear ? `${parts.day} ${monthName} ${parts.year}` : `${parts.day} ${monthName}`;
}

export function daysBetweenIso(fromIso: string, toIso: string): number | null {
  const from = parseIsoDate(fromIso);
  const to = parseIsoDate(toIso);
  if (!from || !to) return null;
  const fromMs = Date.UTC(from.year, from.month - 1, from.day);
  const toMs = Date.UTC(to.year, to.month - 1, to.day);
  return Math.round((toMs - fromMs) / 86_400_000);
}

export function formatLastRead(checkedAt: string | null, today: string, ok: number, total: number): string {
  if (!checkedAt) return copy.notReadYet;
  const istMs = Date.parse(asUtc(checkedAt)) + 330 * 60_000;
  if (!Number.isFinite(istMs)) return copy.notReadYet;
  const istDate = new Date(istMs);
  const istYmd = `${istDate.getUTCFullYear()}-${String(istDate.getUTCMonth() + 1).padStart(2, "0")}-${String(istDate.getUTCDate()).padStart(2, "0")}`;
  const when = istYmd === today ? formatClock(checkedAt) : formatStamp(checkedAt);
  return copy.lastRead(when, ok, total);
}

export function formatDecision(row: Pick<RadarRow, "status" | "matched" | "note">): string {
  let base: string;
  if (row.status === "new") {
    base = row.matched ? copy.decision.open : copy.decision.none;
  } else {
    base = copy.decision.labels[row.status];
  }
  const note = row.note?.trim();
  if (!note) return base;
  const shortNote = note.length > 60 ? `${note.slice(0, 60)}…` : note;
  return `${base}: ${shortNote}`;
}

export interface RadarItem extends RadarRow {
  pages: number | null;
  page_url: string;
  pdf_url: string | null;
  words: string[];
  dates: { date: string; quote: string }[];
  areas: { touches: string; paths: string[]; needs: string }[];
  copy_text: string;
  decided_by: string | null;
  decided_at: string | null;
}

export async function fetchRadar(tab: RadarTab, page = 1, signal?: AbortSignal): Promise<RadarList> {
  return adminFetch<RadarList>(`/radar?tab=${tab}&page=${page}`, signal ? { signal } : undefined);
}

export async function fetchRadarItem(id: number, signal?: AbortSignal): Promise<RadarItem> {
  return adminFetch<RadarItem>(`/radar/${id}`, signal ? { signal } : undefined);
}

export async function decide(
  id: number,
  body: { status: Exclude<RadarStatus, "new">; deadline: string | null; note: string },
): Promise<RadarItem> {
  return adminFetch<RadarItem>(`/radar/${id}/decision`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function checkNow(): Promise<{ execution_id: number }> {
  return adminFetch<{ execution_id: number }>("/radar/check-now", {
    method: "POST",
  });
}
