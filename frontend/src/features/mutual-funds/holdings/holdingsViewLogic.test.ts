import { expect, it } from "vitest";
import { byFundRows, strip, viewFromRoute } from "./holdingsViewLogic";
import { fxByFund } from "./fixtures/byFundFixtures";

it.each([
  ["/portfolio/mutual-funds/holdings", "", "by-fund"],
  ["/portfolio/mutual-funds/holdings", "?view=across", "across"],
  ["/portfolio/mutual-funds/holdings/x-ray", "", "x-ray"],
  ["/portfolio/mutual-funds/holdings/x-ray", "?view=across&fund=crest", "x-ray"],
  ["/portfolio/mutual-funds/holdings", "?view=x-ray", "x-ray"],
  ["/portfolio/mutual-funds/holdings", "?view=unknown", "by-fund"],
])("viewFromRoute(%s, %s) = %s", (path, search, expected) => {
  expect(viewFromRoute(path, search)).toBe(expected);
});

it("state 12: strip facts use the first chip and disclosure month", () => {
  expect(strip(fxByFund)).toEqual({ month: "November", changes: 14, stock: "Bharti Airtel", direction: "rose", before: "0.8", after: "1.0" });
  const falling = structuredClone(fxByFund);
  falling.hero.chips = [fxByFund.exposure.rows[5]];
  expect(strip(falling)).toMatchObject({ stock: "Infosys", direction: "fell", before: "3.4", after: "3.0" });
});

it("hides a strip without changes, a chip, a month or an exposure move", () => {
  expect(strip({ ...fxByFund, hero: { ...fxByFund.hero, changes_total: 0 } })).toBeNull();
  expect(strip({ ...fxByFund, hero: { ...fxByFund.hero, chips: [] } })).toBeNull();
  expect(strip({ ...fxByFund, pair: { previous_month: null, current_month: null } })).toBeNull();
  const unchanged = structuredClone(fxByFund);
  unchanged.hero.chips[0].after = unchanged.hero.chips[0].before;
  expect(strip(unchanged)).toBeNull();
});

it("preserves all five API rows, formats values and builds fund-specific X-Ray links", () => {
  const rows = byFundRows(fxByFund);
  expect(rows.map(row => row.name)).toEqual(["Alpha Flexi Cap", "Beacon Large Cap", "Delta Short Duration", "Crest Mid Cap", "Echo ELSS Tax Saver"]);
  expect(rows.map(row => row.statusText)).toEqual(["6 changes", "No changes", "Debt fund", "7 changes", "Not in your top 3"]);
  expect(rows[0]).toMatchObject({ schemeId: "alpha", value: "₹11.25 L", topHoldings: "HDFC Bank 8.2% · ICICI Bank 5.9% · Infosys 5.1%", holdingsCount: 64, href: "/portfolio/mutual-funds/holdings/x-ray?fund=alpha" });
  expect(rows[2].topHoldings).toBe("7.18% GOI 2033 11.2% · NABARD 2028 3.1%");
  expect(rows[1].href).toBeNull();
  expect(rows[2].href).toBeNull();
});

it("uses singular NEW copy, encodes ids and handles the two unavailable statuses", () => {
  const xray = structuredClone(fxByFund);
  xray.by_fund[0] = { ...xray.by_fund[0], scheme_id: "fund / 1", this_month: "changes:1" };
  xray.by_fund[1].this_month = "not_available";
  xray.by_fund[2].this_month = "one_month";
  const rows = byFundRows(xray);
  expect(rows[0]).toMatchObject({ statusText: "1 change", href: "/portfolio/mutual-funds/holdings/x-ray?fund=fund%20%2F%201" });
  expect(rows[1]).toMatchObject({ statusText: "Holdings not available", href: null });
  expect(rows[2]).toMatchObject({ statusText: "One month so far", href: null });
});

it("percent_shows_max_two_decimals", () => {
  const longFrac = structuredClone(fxByFund);
  longFrac.hero.chips[0] = { ...longFrac.hero.chips[0], before: "9.4177", after: "10.0001" };
  expect(strip(longFrac)).toMatchObject({ before: "9.42", after: "10" });
});

it("overlap_never_over_100", () => {
  const overHundred = structuredClone(fxByFund);
  overHundred.hero.chips[0] = { ...overHundred.hero.chips[0], before: "95.5", after: "104.25" };
  expect(strip(overHundred)).toMatchObject({ before: "95.5", after: "100" });
});
