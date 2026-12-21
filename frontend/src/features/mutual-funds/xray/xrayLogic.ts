import { compareDecimalStrings, sumDecimalStrings } from "../../../lib/decimal";
import { formatPercent } from "../../../lib/format";
import * as copy from "./xrayCopy";
import type { FundXray, XrayFund, XrayHeroData } from "./xrayTypes";

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

function magnitude(value: string): string { return value.replace(/^[+-]/, ""); }

function multiply(value: string, numerator: bigint, denominatorScale: number): string {
  const [whole, fraction = ""] = magnitude(value).split(".");
  const digits = (BigInt(whole + fraction) * numerator).toString().padStart(fraction.length + denominatorScale + 1, "0");
  const scale = fraction.length + denominatorScale;
  return scale === 0 ? digits : `${digits.slice(0, -scale)}.${digits.slice(-scale)}`;
}

export function heatAlpha(delta: string): number {
  const alpha = sumDecimalStrings(["0.08", multiply(delta, 275n, 3)]);
  return Number(compareDecimalStrings(alpha, "0.63") > 0 ? "0.63" : alpha);
}

export function barWidthPct(delta: string, scale: 25 | 125): number {
  const width = multiply(delta, BigInt(scale), 0);
  return Number(compareDecimalStrings(width, "50") > 0 ? "50" : width);
}

export function monthLong(iso: string): string { return MONTHS[Number(iso.slice(5, 7)) - 1] ?? ""; }
export function monthShort(iso: string): string { return monthLong(iso).slice(0, 3); }

export function heroSentence(hero: XrayHeroData, scopeName: string | null): string {
  if (hero.changes_total === 0) return copy.heroNoChanges;
  const moves = [
    hero.sector_up ? copy.heroRise.replace("{sector}", hero.sector_up.sector).replace("{delta}%", formatPercent(magnitude(hero.sector_up.delta))) : null,
    hero.sector_down ? copy.heroFall.replace("{sector}", hero.sector_down.sector).replace("{delta}%", formatPercent(magnitude(hero.sector_down.delta))) : null,
  ].filter((part): part is string => part !== null).join(" and ");
  const template = moves ? (scopeName ? copy.heroMember : copy.heroFamily) : (scopeName ? copy.heroMemberChanges : copy.heroFamilyChanges);
  return template.replaceAll("{name}", scopeName ?? "").replace("{n}", String(hero.changes_total)).replace("{moves}", moves);
}

export function isUnavailable(fund: XrayFund): boolean { return fund.state === "holdings_not_available"; }

export function defaultSelectedFundId(xray: FundXray): string | null {
  return (xray.funds.find(fund => fund.state === "ready" || fund.state === "no_changes") ?? xray.funds[0])?.scheme_id ?? null;
}
