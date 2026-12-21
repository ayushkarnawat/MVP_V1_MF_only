import { compareDecimalStrings } from "../../../lib/decimal";
import type { WhatIfDraft, WhatIfRequest, WhatIfResult, WhatIfStep } from "./whatIfTypes";

export const WHAT_IF_STEPS: readonly WhatIfStep[] = ["sell", "replace", "costs", "assumptions", "compare"];
const DECIMAL = /^[+-]?\d+(?:\.\d*)?$/;

export function draftDefaults(): WhatIfDraft {
  return { memberId: null, sells: [], buys: [], keepCagr: "", switchCagr: "", horizonYears: "10", overrides: { exit_loads: [], no_exit_load: [], exemption_used: null } };
}

export function validateReturn(text: string): "ok" | "not_a_number" | "out_of_range" {
  if (!DECIMAL.test(text)) return "not_a_number";
  return compareDecimalStrings(text, "-20") < 0 || compareDecimalStrings(text, "30") > 0 ? "out_of_range" : "ok";
}

function validHorizon(text: string): boolean {
  return /^\d+$/.test(text) && compareDecimalStrings(text, "1") >= 0 && compareDecimalStrings(text, "30") <= 0;
}

function validSells(draft: WhatIfDraft): boolean {
  return !!draft.memberId && draft.sells.length > 0 && draft.sells.every(sell =>
    !!sell.scheme_id && DECIMAL.test(sell.value) && compareDecimalStrings(sell.value, "0") > 0 &&
    (sell.by !== "pct" || compareDecimalStrings(sell.value, "100") <= 0));
}

export function stepState(step: WhatIfStep, current: WhatIfStep): "done" | "on" | "todo" {
  const delta = WHAT_IF_STEPS.indexOf(step) - WHAT_IF_STEPS.indexOf(current);
  return delta < 0 ? "done" : delta === 0 ? "on" : "todo";
}

export function canAdvance(step: WhatIfStep, draft: WhatIfDraft, response: WhatIfResult | null): boolean {
  if (!response) return false;
  switch (step) {
    case "sell": return validSells(draft) && draft.sells.every(sell => response.lots.some(block => block.scheme_id === sell.scheme_id && block.lots.length > 0));
    // A successful, matching server allocation certifies the split. Never add percentages here.
    case "replace": return draft.buys.length >= 1 && draft.buys.length <= 3 &&
      new Set(draft.buys.map(buy => buy.scheme_id)).size === draft.buys.length &&
      response.buy_amounts.length === draft.buys.length && draft.buys.every(buy =>
        DECIMAL.test(buy.pct) && compareDecimalStrings(buy.pct, "0") > 0 && response.buy_amounts.some(amount =>
          amount.scheme_id === buy.scheme_id && compareDecimalStrings(amount.pct, buy.pct) === 0));
    case "costs": return response.needs_input.length === 0 && !response.withheld && response.costs?.reinvestable != null;
    case "assumptions": return validateReturn(draft.keepCagr) === "ok" && validateReturn(draft.switchCagr) === "ok" && validHorizon(draft.horizonYears) && canAdvance("costs", draft, response);
    case "compare": return false;
  }
}

/** Shift a user percentage two places left, keeping every digit. */
function returnFraction(text: string): string {
  const negative = text.startsWith("-");
  const [whole, fraction = ""] = text.replace(/^[+-]/, "").split(".");
  const digits = whole.padStart(3, "0");
  const integer = digits.slice(0, -2).replace(/^0+(?=\d)/, "");
  const decimals = `${digits.slice(-2)}${fraction}`.replace(/0+$/, "");
  const value = `${integer}${decimals ? `.${decimals}` : ""}`;
  return negative && /[1-9]/.test(value) ? `-${value}` : value;
}

export function draftRequest(draft: WhatIfDraft, saleDate: string | null = null): WhatIfRequest | null {
  if (!validSells(draft) || !validHorizon(draft.horizonYears)) return null;
  if (draft.buys.length > 3 || draft.buys.some(buy => !buy.scheme_id || !DECIMAL.test(buy.pct) || compareDecimalStrings(buy.pct, "0") <= 0)) return null;
  const hasReturns = draft.keepCagr !== "" || draft.switchCagr !== "";
  if (hasReturns && (validateReturn(draft.keepCagr) !== "ok" || validateReturn(draft.switchCagr) !== "ok")) return null;
  return { member_id: draft.memberId!, sells: draft.sells, buys: draft.buys,
    keep_cagr: hasReturns ? returnFraction(draft.keepCagr) : null, switch_cagr: hasReturns ? returnFraction(draft.switchCagr) : null,
    horizon_years: Number(draft.horizonYears), overrides: draft.overrides, sale_date: saleDate };
}

// Only the chart's final opacity/height uses numbers. Money remains a decimal string.
export function heatAlpha(lakh: string): number {
  return Math.min(0.63, 0.08 + 0.06875 * Math.abs(Number(lakh)));
}

export function heatSign(lakh: string): "pos" | "neg" {
  return compareDecimalStrings(lakh, "0") < 0 ? "neg" : "pos";
}

export function barHeightPx(value: string, max: string): number {
  if (compareDecimalStrings(max, "0") <= 0) return 0;
  return Math.max(0, Math.min(80, Number(value) / Number(max) * 80));
}

export function lakhLabel(rupees: string, decimals: 1 | 2, signed: boolean): string {
  const match = rupees.match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return "—";
  const fraction = match[3] ?? "";
  const magnitude = BigInt(match[2] + fraction);
  const divisor = 10n ** BigInt(5 + fraction.length - decimals);
  const rounded = (magnitude + divisor / 2n) / divisor;
  const digits = rounded.toString().padStart(decimals + 1, "0");
  const prefix = rounded === 0n ? "" : match[1] === "-" ? "-" : signed ? "+" : "";
  return `${prefix}${digits.slice(0, -decimals)}.${digits.slice(-decimals)}`;
}
