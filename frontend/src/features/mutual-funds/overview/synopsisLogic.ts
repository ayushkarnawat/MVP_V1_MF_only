import { compareDecimalStrings } from "../../../lib/decimal";
import { formatCompactRupees, formatPercent } from "../../../lib/format";
import type { FundWeight, HoldingRow, SmallHoldings, SourceGroup, StaleMember } from "../types";
import { synopsisCopy as copy, synopsisText } from "./synopsisCopy";

export interface SmallLineView { kind: "some" | "none" | "one"; heading: string; detail: string; items: FundWeight[]; more: number }
export interface StaleView { heading: string; detail: string; actions: { memberId: string; label: string }[] }
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const first = (name: string) => name.trim().split(/\s+/)[0];
const names = (values: string[]) => values.length < 2 ? (values[0] ?? "") : `${values.slice(0, -1).join(", ")} and ${values.at(-1)}`;
function dateLabel(date: string, year: boolean): string {
  const [y, m, d] = date.split("-");
  return `${Number(d)} ${MONTHS[Number(m) - 1]}${year ? ` ${y}` : ""}`;
}
export function sourceLine(groups: SourceGroup[], _scopeIsMember: boolean): string {
  if (!groups.length) return "";
  if (groups.length === 1) {
    const group = groups[0];
    return synopsisText(group.source === "cas" ? copy.sourceCas : copy.sourceMfc, { date: dateLabel(group.as_of, true) });
  }
  return groups.map(group => synopsisText(group.source === "cas" ? copy.sourceMixedCas : copy.sourceMixedMfc, { Names: names(group.member_names.map(first)), date: dateLabel(group.as_of, false) })).join(" · ");
}
function scaled(value: string, places: number): bigint {
  const [whole, fraction = ""] = value.split(".");
  return BigInt(whole + fraction.padEnd(places, "0"));
}
export function ladderHeightPx(pct: string, maxPct: string): number {
  const places = Math.max(pct.split(".")[1]?.length ?? 0, maxPct.split(".")[1]?.length ?? 0);
  const value = scaled(pct, places), max = scaled(maxPct, places);
  if (max <= 0n) return 4;
  return Number(40n + (400n * value * 2n + max) / (2n * max)) / 10;
}
export function ladderLinePx(linePct: string, maxPct: string): number { return ladderHeightPx(linePct, maxPct); }
export function trimPercent(value: string): string {
  const formatted = formatPercent(value);
  return formatted.replace(/\.0%$/, "%");
}
export function smallLine(s: SmallHoldings, scopeName: string): SmallLineView {
  const line = trimPercent(s.line_pct).slice(0, -1);
  const base = { items: [] as FundWeight[], more: 0, detail: "" };
  if (s.weights.length === 1) return { ...base, kind: "one", heading: synopsisText(copy.oneFund, { line }) };
  if (!s.items.length) return { ...base, kind: "none", heading: synopsisText(copy.noneSmall, { First: first(scopeName), n: s.weights.length, line }), detail: s.smallest ? synopsisText(copy.smallest, { Fund: s.smallest.fund_name, n: trimPercent(s.smallest.pct).slice(0, -1) }) : "" };
  return { kind: "some", heading: synopsisText(copy.smallCount, { k: s.items.length, line }), detail: synopsisText(copy.smallTogether, { amount: formatCompactRupees(s.total_value), n: formatPercent(s.total_pct).slice(0, -1) }), items: s.items.slice(0, 2), more: Math.max(0, s.items.length - 2) };
}
export function navChip(holdings: HoldingRow[]): string | null {
  const dates = holdings.filter(row => !row.nav_unavailable && row.current_value !== null && compareDecimalStrings(row.current_value, "0") > 0 && row.current_nav_date).map(row => row.current_nav_date as string).sort();
  return dates.length ? synopsisText(copy.navChip, { date: dateLabel(dates[0], false) }) : null;
}
export function staleLine(stale: StaleMember[]): StaleView | null {
  if (!stale.length) return null;
  return {
    heading: stale.map(member => synopsisText(copy.staleHeading, { First: first(member.name), n: member.days })).join("; "),
    detail: stale.length === 1 ? synopsisText(copy.staleDetail, { date: dateLabel(stale[0].last_date, true) }) : copy.staleManyDetail,
    actions: stale.map(member => ({ memberId: member.member_id, label: synopsisText(copy.staleAction, { First: first(member.name) }) })),
  };
}
