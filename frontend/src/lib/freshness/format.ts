import { formatDate } from "../format";
import { FR } from "./freshnessCopy";
import type { FreshnessRow } from "./types";

const firstName = (row: FreshnessRow) => row.name.trim().split(/\s+/)[0];
export function rowsInScope(rows: FreshnessRow[], scope: { viewMode: "aggregate" | "member"; memberId: string | null }): FreshnessRow[] {
  return scope.viewMode === "aggregate" ? rows : rows.filter(row => row.member_id === scope.memberId);
}
export function chipText(rows: FreshnessRow[], dataLine: string | null): { text: string; tone: "ok" | "warn" } {
  const outdated = rows.filter(row => row.status === "outdated");
  const due = outdated.length ? outdated : rows.filter(row => row.status === "due_soon");
  if (!due.length) return { text: dataLine ?? FR.noData, tone: "ok" };
  return { text: due.length === 1 ? FR.chipOne(firstName(due[0]), due[0].days ?? 0) : FR.chipMany(due.length), tone: "warn" };
}
export function barModel(rows: FreshnessRow[]): { names: string[]; rows: FreshnessRow[] } | null {
  const outdated = rows.filter(row => row.status === "outdated");
  return outdated.length ? { names: outdated.map(firstName), rows: outdated } : null;
}
export function ageText(days: number | null): string {
  return days === null ? FR.noData : days === 0 ? FR.today : days === 1 ? FR.oneDay : FR.days(days);
}
const dismissalKey = (userId: string) => `unifolio:freshness:bar:${userId}`;
export function dismissBar(userId: string, now: number): void {
  try { localStorage.setItem(dismissalKey(userId), String(now + 7 * 86400000)); } catch { /* Storage may be unavailable. */ }
}
export function barDismissed(userId: string, now: number): boolean {
  try {
    const until = localStorage.getItem(dismissalKey(userId));
    return until !== null && Number(until) > now;
  } catch { return false; }
}
export function formatDayMonth(iso: string): string {
  return formatDate(iso).replace(/ \d{4}$/, "").replace(/^0(\d)/, "$1");
}
