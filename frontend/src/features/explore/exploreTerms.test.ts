import { expect, it } from "vitest";
import risk from "./fixtures/risk.json";
import { exploreTerms } from "./exploreTerms";

it("pins the owner-approved R-squared and annualised daily volatility tips", () => {
  expect(exploreTerms.r_squared).toBe("How closely the fund's moves follow its benchmark, from 0 (not at all) to 1 (exactly).");
  expect(exploreTerms.volatility_3y).toBe("How much the fund's daily returns swing around their average, scaled to a yearly figure; a bigger number means a bumpier ride.");
});

it("has exactly the research term keys", () => {
  expect(Object.keys(exploreTerms).sort()).toEqual(["volatility_3y", "sharpe_3y", "sortino", "beta", "max_drawdown_3y", "down_capture", "alpha", "up_capture", "information_ratio", "r_squared", "pe", "pb", "expense_ratio", "aum", "flows", "nav", "tracking_error"].sort());
});
it("explains every backend risk metric", () => {
  for (const metric of risk.metrics) expect(exploreTerms).toHaveProperty(metric.key);
});
it("uses one short trimmed sentence per term", () => {
  for (const text of Object.values(exploreTerms)) {
    expect(text).toBe(text.trim());
    expect(text.endsWith(".")).toBe(true);
    expect(text.match(/[.!?]/g)).toHaveLength(1);
    expect(text.length).toBeLessThan(140);
  }
});
it("contains no advice or promise words", () => {
  for (const text of Object.values(exploreTerms)) expect(text).not.toMatch(/\b(buy|sell|should|recommend|recommended|best|worst|guarantee|guaranteed|safe|must)\b/i);
});
it("contains no emoji", () => {
  for (const text of Object.values(exploreTerms)) expect(text).not.toMatch(/\p{Extended_Pictographic}/u);
});
