import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it } from "vitest";
import { compareSchema, scenariosSchema, screenerSchema, stockFundsSchema } from "../types";

// vitest runs from the frontend folder; the jsdom environment has no file: import.meta.url.
const ROOT = process.cwd();
const fixtures = { screener: screenerSchema, compare: compareSchema, stock_funds: stockFundsSchema, scenarios: scenariosSchema };
const read = (name: string) => JSON.parse(readFileSync(resolve(ROOT, `src/features/explore/fixtures/${name}.json`), "utf8"));

for (const [name, schema] of Object.entries(fixtures)) {
  it(`${name} satisfies its wire contract`, () => { expect(schema.check(read(name), name)).toEqual([]); });
  const backend = resolve(ROOT, `../backend/tests/golden/explore/${name}.json`);
  // The frontend-only mirror has no backend goldens.
  it.skipIf(!existsSync(backend))(`${name} is a byte-identical backend golden`, () => {
    expect(readFileSync(resolve(ROOT, `src/features/explore/fixtures/${name}.json`))).toEqual(readFileSync(backend));
  });
  it(`${name} rejects an unknown extra field`, () => {
    expect(schema.check({ ...read(name), extra: true }, name).length).toBeGreaterThan(0);
  });
}

it.each([{ stale: "no" }, { plan: "other" }, { hint: "other" }, { applied_filters: [1] }])("screener rejects invalid envelope %j", patch => {
  expect(screenerSchema.check({ ...read("screener"), ...patch }, "screener").length).toBeGreaterThan(0);
});
it("screener requires held in each shared list row", () => {
  const value = read("screener"); delete value.rows[0].held;
  expect(screenerSchema.check(value, "screener").length).toBeGreaterThan(0);
});
it.each([{ stale: "no" }, { max_funds: 5 }])("compare rejects invalid envelope %j", patch => {
  expect(compareSchema.check({ ...read("compare"), ...patch }, "compare").length).toBeGreaterThan(0);
});
it("compare requires portfolio overlap", () => {
  const value = read("compare"); delete value.rows[0].portfolio_overlap;
  expect(compareSchema.check(value, "compare").length).toBeGreaterThan(0);
});
it("compare rejects an invalid pair status", () => {
  const value = read("compare"); value.pair_overlaps[0].status = "maybe";
  expect(compareSchema.check(value, "compare").length).toBeGreaterThan(0);
});
it("compare requires a pair's missing list", () => {
  const value = read("compare"); delete value.pair_overlaps[0].missing;
  expect(compareSchema.check(value, "compare").length).toBeGreaterThan(0);
});
it("compare accepts no stock holdings as a pair reason", () => {
  const value = read("compare"); value.pair_overlaps[0].reason = "no_stock_holdings";
  expect(compareSchema.check(value, "compare")).toEqual([]);
});
it.each(["top10_weight", "manager_name", "manager_since"])("compare requires %s on each fund", field => {
  const value = read("compare"); delete value.rows[0][field];
  expect(compareSchema.check(value, "compare").length).toBeGreaterThan(0);
});
it("compare accepts null top 10 weight and manager fields", () => {
  const value = read("compare"); Object.assign(value.rows[0], { top10_weight: null, manager_name: null, manager_since: null });
  expect(compareSchema.check(value, "compare")).toEqual([]);
});
it.each([{ top10_weight: 42 }, { top10_weight: "high" }, { manager_name: 7 }, { manager_since: "April 2019" }])("compare rejects invalid manager or top 10 field %j", patch => {
  const value = read("compare"); Object.assign(value.rows[0], patch);
  expect(compareSchema.check(value, "compare").length).toBeGreaterThan(0);
});
it.each([{ basis: "other" }, { plan: "other" }, { reason: "other" }])("stock lookup rejects invalid envelope %j", patch => {
  expect(stockFundsSchema.check({ ...read("stock_funds"), ...patch }, "stock_funds").length).toBeGreaterThan(0);
});
it.each(["weight", "held"])("stock lookup requires %s", field => {
  const value = read("stock_funds"); delete value.rows[0][field];
  expect(stockFundsSchema.check(value, "stock_funds").length).toBeGreaterThan(0);
});
it("stock lookup accepts unknown ISIN with nullable metadata and no rows", () => {
  expect(stockFundsSchema.check({ ...read("stock_funds"), rows: [], stock_name: null, as_of: null, reason: "unknown_isin" }, "stock_funds")).toEqual([]);
});
it.each([{ status: "other" }, { reason: "other" }])("scenarios reject invalid row %j", patch => {
  const value = read("scenarios"); Object.assign(value.rows[0], patch);
  expect(scenariosSchema.check(value, "scenarios").length).toBeGreaterThan(0);
});
it("scenarios require is_proxied", () => {
  const value = read("scenarios"); delete value.rows[0].is_proxied;
  expect(scenariosSchema.check(value, "scenarios").length).toBeGreaterThan(0);
});
it("scenarios accept no stored results", () => {
  expect(scenariosSchema.check({ ...read("scenarios"), computed_at: null, rows: [] }, "scenarios")).toEqual([]);
});
it("scenarios accept estimated status", () => {
  const value = read("scenarios"); value.rows[0].status = "estimated";
  expect(scenariosSchema.check(value, "scenarios")).toEqual([]);
});
