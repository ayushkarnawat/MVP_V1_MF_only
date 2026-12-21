import { compareDecimalStrings } from "../../../lib/decimal";
import { formatCompactRupees, formatPercent } from "../../../lib/format";
import { cardOneMonth, cardUnavailable } from "../xray/xrayCopy";
import { monthLong } from "../xray/xrayLogic";
import type { FundXray, XrayByFund } from "../xray/xrayTypes";
import * as copy from "./holdingsViewCopy";

export type HoldingsView = "by-fund" | "across" | "x-ray";
export interface StripFacts {
  month: string;
  changes: number;
  stock: string;
  direction: "rose" | "fell";
  before: string;
  after: string;
}
export interface ByFundRow {
  schemeId: string;
  name: string;
  value: string;
  topHoldings: string;
  holdingsCount: number;
  statusText: string;
  href: string | null;
}

export function viewFromRoute(pathname: string, search: string): HoldingsView {
  if (pathname.replace(/\/$/, "").endsWith("/holdings/x-ray")) return "x-ray";
  const view = new URLSearchParams(search).get("view");
  return view === "across" || view === "x-ray" ? view : "by-fund";
}

export function formatMaxTwoDecimals(value: string, cap100 = true): string {
  const s = value.trim();
  const match = s.match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return value;
  const isNeg = match[1] === "-";
  const intPart = match[2];
  const frac = match[3] ?? "";
  if (cap100 && !isNeg) {
    const wholeVal = BigInt(intPart);
    if (wholeVal > 100n || (wholeVal === 100n && BigInt(frac || "0") > 0n)) {
      return "100";
    }
  }
  if (frac.length <= 2) return value;
  let scaled = BigInt(intPart + frac.slice(0, 2));
  if (frac[2] >= "5") scaled += 1n;
  if (cap100 && !isNeg && scaled >= 10000n) return "100";
  const whole = scaled / 100n;
  const rem = (scaled % 100n).toString().padStart(2, "0").replace(/0+$/, "");
  return (isNeg && scaled > 0n ? "-" : "") + whole.toString() + (rem ? `.${rem}` : "");
}

export function strip(xray: FundXray): StripFacts | null {
  const chip = xray.hero.chips[0];
  if (xray.hero.changes_total === 0 || !chip || !xray.pair.current_month) return null;
  const direction = compareDecimalStrings(chip.after, chip.before);
  if (direction === 0) return null;
  return {
    month: monthLong(xray.pair.current_month), changes: xray.hero.changes_total,
    stock: chip.name, direction: direction > 0 ? "rose" : "fell",
    before: formatMaxTwoDecimals(chip.before), after: formatMaxTwoDecimals(chip.after),
  };
}

function statusText(status: XrayByFund["this_month"]): string {
  switch (status) {
    case "no_changes": return copy.noChanges;
    case "debt_fund": return copy.debtFund;
    case "not_in_top3": return copy.notInTopThree;
    case "not_available": return cardUnavailable;
    case "one_month": return cardOneMonth;
    default: {
      const count = status.slice("changes:".length);
      return count === "1" ? copy.oneChange : copy.changes.replace("{n}", count);
    }
  }
}

export function byFundRows(xray: FundXray): ByFundRow[] {
  return xray.by_fund.map(fund => ({
    schemeId: fund.scheme_id, name: fund.name, value: formatCompactRupees(fund.value),
    topHoldings: fund.top_three.map(stock => `${stock.name} ${formatPercent(stock.weight)}`).join(" · "),
    holdingsCount: fund.holdings_count, statusText: statusText(fund.this_month),
    href: fund.this_month.startsWith("changes:") ? `/portfolio/mutual-funds/holdings/x-ray?fund=${encodeURIComponent(fund.scheme_id)}` : null,
  }));
}
