import { describe, expect, it } from "vitest";
import { barWidthPct, defaultSelectedFundId, heatAlpha, heroSentence, isUnavailable, monthLong, monthShort } from "./xrayLogic";
import { fxEquityDefault, fxHoldingsNotAvailable, fxMemberPriya } from "./fixtures/xrayFixtures";

describe("X-Ray display logic", () => {
  it.each([["0.0", 0.08], ["+0.4", 0.19], ["+1.8", 0.575], ["+2.1", 0.63], ["-1.3", 0.4375]])("heatAlpha(%s) = %s", (delta, expected) => {
    expect(heatAlpha(String(delta))).toBe(expected);
  });
  it.each([["1.8", 25, 45], ["1.4", 25, 35], ["0.3", 25, 7.5], ["-1.3", 25, 32.5], ["0.2", 125, 25], ["9", 125, 50]])("barWidthPct(%s, %s) = %s", (delta, scale, expected) => {
    expect(barWidthPct(String(delta), scale as 25 | 125)).toBe(expected);
  });
  it("labels disclosure months without locale or timezone dependence", () => {
    expect(monthShort("2026-11-01")).toBe("Nov");
    expect(monthLong("2026-11-01")).toBe("November");
    expect(monthShort("2026-01-01")).toBe("Jan");
    expect(monthLong("2026-12-01")).toBe("December");
  });
  it("builds the family and member hero sentences", () => {
    expect(heroSentence(fxEquityDefault.hero, null)).toBe("Your top 3 funds made 14 changes. For you, Telecom rose 0.3% and IT fell 0.4%.");
    expect(heroSentence(fxMemberPriya.hero, "Priya")).toBe("Priya’s top 3 funds made 12 changes. For Priya, Healthcare rose 0.4%.");
    expect(heroSentence({ ...fxEquityDefault.hero, changes_total: 0 }, null)).toBe("No changes in your top funds this month.");
    expect(heroSentence({ ...fxEquityDefault.hero, sector_up: { sector: "Telecom", delta: "0.3000" }, sector_down: null }, null)).toBe("Your top 3 funds made 14 changes. For you, Telecom rose 0.3%.");
    expect(heroSentence({ ...fxEquityDefault.hero, sector_up: null, sector_down: null }, null)).toBe("Your top 3 funds made 14 changes.");
  });
  it("selects the first ready or quiet fund, then falls back to the first", () => {
    const unavailable = fxHoldingsNotAvailable.funds[2];
    expect(isUnavailable(unavailable)).toBe(true);
    expect(isUnavailable(fxEquityDefault.funds[0])).toBe(false);
    expect(defaultSelectedFundId({ ...fxEquityDefault, funds: [unavailable, fxEquityDefault.funds[1]] })).toBe(fxEquityDefault.funds[1].scheme_id);
    expect(defaultSelectedFundId({ ...fxEquityDefault, funds: [unavailable] })).toBe(unavailable.scheme_id);
    expect(defaultSelectedFundId({ ...fxEquityDefault, funds: [] })).toBeNull();
  });
});
