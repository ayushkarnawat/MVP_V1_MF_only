import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it } from "vitest";
import fixtures from "./home_portfolio.json";
import { homePortfolioSchema } from "./homePortfolioSchema";

const backendGolden = resolve(process.cwd(), "../backend/tests/golden/explore/home_portfolio.json");
it.skipIf(!existsSync(backendGolden))("copies all three backend golden cases byte for byte", () => {
  const local = resolve(process.cwd(), "src/features/explore/fixtures/home_portfolio.json");
  const backend = backendGolden;
  expect(readFileSync(local)).toEqual(readFileSync(backend));
});

for (const [name, value] of Object.entries(fixtures)) {
  it(`guards the ${name} home portfolio fixture`, () => {
    expect(homePortfolioSchema.check(value, name)).toEqual([]);
  });
}

it("rejects missing fields, numeric percentages and ready fields in pending results", () => {
  for (const value of [
    { ...fixtures.ready, funds_held: -1 },
    { ...fixtures.ready, categories: "7" },
    { ...fixtures.ready, allocation: [{ label: "Example", share_pct: 100 }] },
    { ...fixtures.ready, largest_category: { label: "Example", share_pct: "30.0" } },
    { ...fixtures.ready, computed_at: "yesterday" },
    { ...fixtures.no_portfolio, allocation: [] },
    { ...fixtures.not_ready, funds_held: 0 },
    { status: "ready" },
  ]) expect(homePortfolioSchema.check(value, "portfolio").length).toBeGreaterThan(0);
});
