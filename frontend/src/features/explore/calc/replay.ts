import type { CalcInput, CalcResult, GrowthPoint, PricePoint } from "../types";
export type { CalcInput, CalcResult, PricePoint } from "../types";

// The app has decimal-string helpers, but no Decimal package or calculation XIRR.
// Keep 24 fractional digits internally; never convert money or rates to Number.
const SCALE = 10n ** 24n;
function decimal(value: string): bigint {
  if (!/^-?\d+(?:\.\d+)?$/.test(value)) throw new RangeError("Invalid decimal");
  const [whole, fraction = ""] = value.replace(/^-/, "").split(".");
  if (fraction.length > 24) throw new RangeError("Decimal precision exceeds 24 places");
  return BigInt(whole + fraction.padEnd(24, "0")) * (value.startsWith("-") ? -1n : 1n);
}
function text(value: bigint): string {
  const absolute = value < 0n ? -value : value;
  const fraction = (absolute % SCALE).toString().padStart(24, "0").replace(/0+$/, "");
  return `${value < 0n ? "-" : ""}${absolute / SCALE}${fraction ? `.${fraction}` : ""}`;
}
const multiply = (a: bigint, b: bigint) => a * b / SCALE;
const divide = (a: bigint, b: bigint) => a * SCALE / b;
function power(base: bigint, exponent: number): bigint {
  let result = SCALE;
  while (exponent > 0) {
    if (exponent % 2 === 1) result = multiply(result, base);
    base = multiply(base, base);
    exponent = Math.floor(exponent / 2);
  }
  return result;
}
const monthIndex = (month: string) => Number(month.slice(0, 4)) * 12 + Number(month.slice(5, 7)) - 1;
function day(date: string): number {
  const millis = Date.parse(`${date}T00:00:00Z`);
  if (!Number.isFinite(millis) || new Date(millis).toISOString().slice(0, 10) !== date) throw new RangeError("Invalid date");
  return millis / 86_400_000;
}
interface Flow { day: number; amount: bigint }
// Solve for the daily growth factor using integer powers, avoiding fractional
// floating-point powers in XIRR. For investment-only replay the root is unique.
function xirr(flows: Flow[], endDay: number, terminal: bigint): string | null {
  if (terminal <= 0n || !flows.some(flow => flow.day < endDay)) return null;
  let low = 0n;
  let high = 2n * SCALE;
  const future = (factor: bigint) => flows.reduce((sum, flow) => sum + multiply(flow.amount, power(factor, endDay - flow.day)), 0n);
  if (future(high) < terminal) return null;
  for (let i = 0; i < 100 && high - low > 1n; i++) {
    const mid = (low + high) / 2n;
    if (future(mid) > terminal) high = mid;
    else low = mid;
  }
  return text(power((low + high) / 2n, 365) - SCALE);
}

export function replay(series: PricePoint[], input: CalcInput): CalcResult {
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(input.startMonth) || !Number.isInteger(input.dayOfMonth)
    || input.dayOfMonth < 1 || input.dayOfMonth > 28
    || !["sip", "lumpsum"].includes(input.mode) || !["monthly", "quarterly"].includes(input.frequency)) throw new RangeError("Invalid calculator input");
  const amount = decimal(input.amount);
  const step = decimal(input.stepUpPct ?? "0");
  if (amount <= 0n || step < 0n) throw new RangeError("Invalid contribution");
  const empty: CalcResult = { invested: "0", value: null, gain: null, xirrOrCagr: null,
    biggestFall: { pct: "0", month: null, recoveredMonth: null }, instalments: 0,
    benchmarkValue: null, categoryValue: null, growthSeries: [], actualStartMonth: null, startAdjusted: false };
  const sorted = [...series].sort((a, b) => a.date.localeCompare(b.date));
  for (let i = 0; i < sorted.length; i++) {
    day(sorted[i].date);
    if (i > 0 && sorted[i - 1].date.slice(0, 7) === sorted[i].date.slice(0, 7)) throw new RangeError("Duplicate price month");
  }
  const first = sorted.findIndex(point => point.date.slice(0, 7) >= input.startMonth && point.value !== null);
  if (first < 0) return empty;
  const points = sorted.slice(first);
  const actualStartMonth = points[0].date.slice(0, 7);
  const start = monthIndex(actualStartMonth);
  let units = 0n;
  let benchmarkUnits: bigint | null = 0n;
  let categoryUnits: bigint | null = 0n;
  let invested = 0n;
  let peak = 0n;
  let fall = 0n;
  let fallMonth: string | null = null;
  let recoveredMonth: string | null = null;
  const flows: Flow[] = [];
  const growthSeries: GrowthPoint[] = [];
  const comparisonPrice = (value: string | null | undefined): bigint | null => {
    if (value == null) return null;
    const price = decimal(value);
    return price > 0n ? price : null;
  };
  for (const [index, point] of points.entries()) {
    const month = point.date.slice(0, 7);
    const elapsed = monthIndex(month) - start;
    if (elapsed !== index) throw new RangeError("Missing price month");
    if (point.value === null) throw new RangeError("Missing fund price");
    const price = decimal(point.value);
    if (price <= 0n) throw new RangeError("Invalid fund price");
    const benchmark = comparisonPrice(point.benchmarkValue);
    const category = comparisonPrice(point.categoryValue);
    const buys = input.mode === "lumpsum" ? elapsed === 0 : elapsed % (input.frequency === "monthly" ? 1 : 3) === 0;
    if (buys) {
      const contribution = input.mode === "sip" ? multiply(amount, power(SCALE + step / 100n, Math.floor(elapsed / 12))) : amount;
      invested += contribution;
      units += divide(contribution, price);
      benchmarkUnits = benchmarkUnits === null || benchmark === null ? null : benchmarkUnits + divide(contribution, benchmark);
      categoryUnits = categoryUnits === null || category === null ? null : categoryUnits + divide(contribution, category);
      flows.push({ day: day(`${month}-${String(input.dayOfMonth).padStart(2, "0")}`), amount: contribution });
    }
    const value = multiply(units, price);
    growthSeries.push({ date: point.date, invested: text(invested), value: text(value),
      benchmarkValue: benchmarkUnits === null || benchmark === null ? null : text(multiply(benchmarkUnits, benchmark)),
      categoryValue: categoryUnits === null || category === null ? null : text(multiply(categoryUnits, category)) });
    if (price > peak) peak = price;
    const drawdown = divide(price - peak, peak) * 100n;
    if (drawdown < fall) { fall = drawdown; fallMonth = month; recoveredMonth = null; }
    else if (fallMonth !== null && recoveredMonth === null && value >= invested) recoveredMonth = month;
  }
  const last = growthSeries[growthSeries.length - 1];
  return { invested: text(invested), value: last.value, gain: text(decimal(last.value) - invested),
    xirrOrCagr: xirr(flows, day(last.date), decimal(last.value)),
    biggestFall: { pct: text(fall), month: fallMonth, recoveredMonth }, instalments: flows.length,
    benchmarkValue: last.benchmarkValue, categoryValue: last.categoryValue, growthSeries,
    actualStartMonth, startAdjusted: actualStartMonth !== input.startMonth };
}

/** Gain as a whole percentage of the money put in, rounded half away from zero. BigInt only, never a float. */
export function gainPct(gain: string | null, invested: string): string | null {
  if (gain === null) return null;
  const base = decimal(invested);
  if (base <= 0n) return null;
  const scaled = decimal(gain) * 100n;
  const negative = scaled < 0n;
  const whole = ((negative ? -scaled : scaled) + base / 2n) / base;
  return `${negative && whole !== 0n ? "-" : ""}${whole}`;
}

/** True when the fall (a negative percentage string) is deeper than 5%. */
export function isFallBeyondFivePct(pct: string): boolean {
  return decimal(pct) < -5n * SCALE;
}
