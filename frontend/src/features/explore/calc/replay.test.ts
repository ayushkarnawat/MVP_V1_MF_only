import { expect, it } from "vitest";
import { compareDecimalStrings, diffDecimalStrings } from "@/lib/decimal";
import { replay } from "./replay";
import type { CalcInput, PricePoint } from "../types";
import series from "../fixtures/calc_series.json";
import golden from "./replay.golden.json";

const points: PricePoint[] = series.fund.map((point, i) => ({ ...point, benchmarkValue: series.benchmark[i].value }));
const input: CalcInput = { mode: "sip", amount: "1000", startMonth: "2026-01", dayOfMonth: 1, frequency: "monthly" };
function close(actual: string | null, expected: string | null) {
  if (expected === null) { expect(actual).toBeNull(); return; }
  expect(actual).not.toBeNull();
  expect(compareDecimalStrings(diffDecimalStrings(actual!, expected).replace(/^-/, ""), "0.000001")).toBeLessThanOrEqual(0);
}

for (const entry of golden) it(`matches backend Decimal/XIRR: ${entry.name}`, () => {
  const result = replay(points, entry.input as CalcInput);
  for (const key of ["invested", "value", "gain", "xirrOrCagr", "benchmarkValue", "categoryValue"] as const) close(result[key], entry.expected[key]);
  expect(result.instalments).toBe(entry.expected.instalments);
  expect(result.actualStartMonth).toBe(entry.expected.actualStartMonth);
  expect(result.startAdjusted).toBe(entry.expected.startAdjusted);
});

it("changes cash-flow dates without changing month-end purchases", () => {
  const early = replay(points, input);
  const late = replay(points, { ...input, dayOfMonth: 28 });
  expect(late.value).toBe(early.value);
  expect(late.xirrOrCagr).not.toBe(early.xirrOrCagr);
  expect(early.benchmarkValue).toBeNull(); // Missing first purchase price cannot become a cheaper comparison.
});

it("steps up on each anniversary and anchors quarterly purchases to the actual start", () => {
  const months = Array.from({ length: 13 }, (_, i) => ({ date: `${2025 + Math.floor(i / 12)}-${String(i % 12 + 1).padStart(2, "0")}-28`, value: "10", data_flags: [] }));
  const result = replay(months, { ...input, startMonth: "2025-01", stepUpPct: "10" });
  expect(result.invested).toBe("13100");
  expect(result.instalments).toBe(13);
  expect(replay(months, { ...input, startMonth: "2025-02", frequency: "quarterly" }).instalments).toBe(4);
});

it("tracks price drawdown without disguising it with new contributions", () => {
  const result = replay(points.map((p, i) => ({ ...p, value: ["10", "5", "12"][i], benchmarkValue: "10", categoryValue: "10" })), input);
  expect(result.biggestFall).toEqual({ pct: "-50", month: "2026-02", recoveredMonth: "2026-03" });
  expect(result.benchmarkValue).toBe("3000");
  expect(result.categoryValue).toBe("3000");
  expect(result.growthSeries).toHaveLength(3);
});

it("keeps large amounts exact and returns no invented performance for empty or missing prices", () => {
  expect(replay([{ date: "2026-01-31", value: "10" }], { ...input, amount: "9007199254740993.01" }).value).toBe("9007199254740993.01");
  expect(replay([], input)).toMatchObject({ invested: "0", value: null, xirrOrCagr: null, instalments: 0 });
  expect(replay(points, { ...input, startMonth: "2027-01" }).value).toBeNull();
  expect(() => replay(points.map((p, i) => ({ ...p, value: i === 1 ? null : p.value })), input)).toThrow();
  expect(() => replay(points, { ...input, amount: "-1" })).toThrow();
  expect(() => replay(points, { ...input, dayOfMonth: 31 })).toThrow();
  expect(() => replay([points[0], points[2]], input)).toThrow();
});
