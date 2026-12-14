import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it } from "vitest";
import { amcFundsSchema, amcsSchema, categoriesSchema, categoryFundsSchema, watchlistSchema } from "../types";

// vitest runs from the frontend folder; the jsdom environment has no file: import.meta.url.
const ROOT = process.cwd();
const fixtures = { categories: categoriesSchema, category_funds: categoryFundsSchema, amcs: amcsSchema, amc_funds: amcFundsSchema, watchlist: watchlistSchema };
const read = (name: string) => JSON.parse(readFileSync(resolve(ROOT, `src/features/explore/fixtures/${name}.json`), "utf8"));

for (const [name, schema] of Object.entries(fixtures)) {
  const local = resolve(ROOT, `src/features/explore/fixtures/${name}.json`);
  it(`${name} satisfies its wire contract`, () => {
    expect(schema.check(read(name), name)).toEqual([]);
  });
  const backend = resolve(ROOT, `../backend/tests/golden/explore/${name}.json`);
  // The frontend-only mirror has no backend goldens.
  it.skipIf(!existsSync(backend))(`${name} is a byte-identical backend golden`, () => {
    expect(readFileSync(local)).toEqual(readFileSync(backend));
  });
  it(`${name} rejects fields outside its contract and invalid plans`, () => {
    const value = read(name);
    for (const patch of [{ stale: "no" }, { extra: true }, { plan: "other" }]) {
      expect(schema.check({ ...value, ...patch }, name).length).toBeGreaterThan(0);
    }
  });
  it(`${name} rejects a fund row without held`, () => {
    const value = read(name);
    const row = name === "categories" ? value.rows[0].top_funds[0] : value.rows[0];
    // Directory and watchlist rows do not have held in their backend contracts.
    // In those schemas even a complete list-fund row is invalid, including one without held.
    if (name === "amcs" || name === "watchlist") Object.assign(row, read("category_funds").rows[0]);
    delete row.held;
    expect(schema.check(value, name).length).toBeGreaterThan(0);
  });
}

const explainer = {
  key: "flexi_cap", title: "Flexi Cap", invests: "Across company sizes.", drivers: "Market prices.",
  risks: "Prices can fall.", horizon: "Long term.", costs: "Expense ratio.", body: "Category details.",
  version: 1, reviewed_on: "2026-12-07",
};

it("accepts an optional complete category explainer and rejects an incomplete one", () => {
  const value = read("category_funds");
  expect(categoryFundsSchema.check({ ...value, explainer }, "category_funds")).toEqual([]);
  expect(categoryFundsSchema.check({ ...value, explainer: null }, "category_funds")).toEqual([]);
  const { costs: _costs, ...incomplete } = explainer;
  expect(_costs).toBeDefined();
  expect(categoryFundsSchema.check({ ...value, explainer: incomplete }, "category_funds").length).toBeGreaterThan(0);
});

it("rejects an explainer on a fund-house list", () => {
  expect(amcFundsSchema.check({ ...read("amc_funds"), explainer }, "amc_funds").length).toBeGreaterThan(0);
});

// The additive-field goldens (H2-10): held counts, held watchlist rows, and rows with risk band and variants.
const additive = { category_funds_variants: categoryFundsSchema, categories_held: categoriesSchema, watchlist_held: watchlistSchema };
for (const [name, schema] of Object.entries(additive)) {
  const local = resolve(ROOT, `src/features/explore/fixtures/${name}.json`);
  const backend = resolve(ROOT, `../backend/tests/golden/explore/${name}.json`);
  it(`${name} satisfies its wire contract`, () => {
    expect(schema.check(read(name), name)).toEqual([]);
  });
  it.skipIf(!existsSync(backend))(`${name} is a byte-identical backend golden`, () => {
    expect(readFileSync(local)).toEqual(readFileSync(backend));
  });
  it(`${name} rejects fields outside its contract`, () => {
    expect(schema.check({ ...read(name), extra: true }, name).length).toBeGreaterThan(0);
  });
}

it("carries the risk band, holdings date and plan variants on a list row", () => {
  const row = read("category_funds_variants").rows[0];
  expect(row.risk_band).toBe("Moderate");
  expect(row.variants.length).toBeGreaterThan(0);
  const value = read("category_funds_variants");
  for (const patch of [{ risk_band: "Extreme" }, { risk_tone: "red" }, { holdings_as_of: "soon" }, { variants: [{ ...row.variants[0], rank_scope: "first" }] }, { variants: [{ ...row.variants[0], extra: 1 }] }]) {
    value.rows[0] = { ...row, ...patch };
    expect(categoryFundsSchema.check(value, "category_funds_variants").length).toBeGreaterThan(0);
  }
});

it("requires held on a watchlist row and held_count on a category summary", () => {
  const watchlist = read("watchlist_held");
  delete watchlist.rows[0].held;
  expect(watchlistSchema.check(watchlist, "watchlist").length).toBeGreaterThan(0);
  const categories = read("categories_held");
  expect(categories.rows[0].held_count).toBeGreaterThan(0);
  delete categories.rows[0].held_count;
  expect(categoriesSchema.check(categories, "categories").length).toBeGreaterThan(0);
});
