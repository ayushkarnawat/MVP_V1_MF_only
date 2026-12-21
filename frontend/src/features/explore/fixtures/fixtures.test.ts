import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it } from "vitest";
import { calcSeriesSchema, fitSchema, homeFactsSchema, overviewSchema, searchSchema } from "../types";
import { summarySchema } from "../types";

// vitest runs from the frontend folder; the jsdom environment has no file: import.meta.url.
const ROOT = process.cwd();
const SUMMARY = resolve(ROOT, "src/features/individual-fund/fixtures/summary_not_held.json");

for (const [name, schema] of Object.entries({ home: homeFactsSchema, search: searchSchema, portfolio_fit: fitSchema, overview: overviewSchema, calc_series: calcSeriesSchema })) {
  const local = resolve(ROOT, `src/features/explore/fixtures/${name}.json`);
  it(`${name} satisfies its wire contract`, () => {
    expect(schema.check(JSON.parse(readFileSync(local, "utf8")), name)).toEqual([]);
  });
  const backend = resolve(ROOT, `../backend/tests/golden/explore/${name}.json`);
  // The frontend-only mirror has no backend goldens.
  it.skipIf(!existsSync(backend))(`${name} is a byte-identical backend golden`, () => {
    expect(readFileSync(local)).toEqual(readFileSync(backend));
  });
}

for (const name of ["search_empty", "search_only_not_held", "search_with_managers_stocks"]) {
  it(`${name} satisfies its wire contract`, () => {
    const local = resolve(ROOT, `src/features/explore/fixtures/${name}.json`);
    expect(searchSchema.check(JSON.parse(readFileSync(local, "utf8")), name)).toEqual([]);
  });
}

it("accepts absent latest prices and rejects invalid home counts and dates", () => {
  const home = JSON.parse(readFileSync(resolve(ROOT, "src/features/explore/fixtures/home.json"), "utf8"));
  expect(homeFactsSchema.check({ ...home, latest_price_date: null }, "home")).toEqual([]);
  for (const patch of [
    { fund_houses: -1 }, { categories: 1.5 }, { fund_houses: "55" },
    { latest_price_date: "2026-02-31" }, { as_of: null }, { computed_at: "yesterday" },
  ]) {
    expect(homeFactsSchema.check({ ...home, ...patch }, "home").length).toBeGreaterThan(0);
  }
});

it("reuses the individual-fund not-held fixture", () => {
  const value = JSON.parse(readFileSync(SUMMARY, "utf8"));
  expect(summarySchema.check(value, "summary")).toEqual([]);
});

const summaryBackend = resolve(ROOT, "../backend/tests/golden/fund_page/summary_not_held.json");
it.skipIf(!existsSync(summaryBackend))("the reused summary is byte-identical to the backend golden", () => {
  expect(readFileSync(SUMMARY)).toEqual(readFileSync(summaryBackend));
});
