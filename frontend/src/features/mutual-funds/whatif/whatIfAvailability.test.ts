import { expect, it } from "vitest";
import * as copy from "./whatIfCopy";
import * as fixtures from "../fixtures/whatIfFixtures";
import * as taxFixtures from "../fixtures/taxGainsFixtures";
import { TAX_GAINS_COPY } from "../tax-gains/taxGainsCopy";

it("formats the actual NAV date through the shared date wording", () => {
  expect(copy.navPriceLabel("2026-11-13")).toBe("NAV as on 13 Nov 2026");
  expect(copy.navPriceLabel(null)).toBe("");
});

it("withholds unsupported and stale fixtures without leaving comparison totals", () => {
  for (const fixture of [fixtures.taxRuleMissing, fixtures.recentPriceMissing]) {
    expect(fixture.response.result).toBeNull();
    expect(fixture.response.costs).toBeNull();
    expect(fixture.response.buy_amounts).toEqual([]);
  }
  expect(fixtures.taxRuleMissing.response.unavailable_funds[0].text).toBe("We can't work out tax for this fund yet.");
  expect(fixtures.recentPriceMissing.response.withheld?.text).toBe("We don't have a recent price for this fund.");
  expect(fixtures.surchargeNotIncluded.response.surcharge_notice).toBe("Surcharge is not included.");
  expect(fixtures.surchargeNotIncluded.response.costs?.tax_total).toBe("27420");
});

it("carries missing tax rules and surcharge into the tax tab fixtures", () => {
  expect(taxFixtures.taxRuleMissing.data.estimated_tax).toBeNull();
  expect(taxFixtures.taxRuleMissing.data.tiles.estimated_tax).toBeNull();
  expect(taxFixtures.taxRuleMissing.data.unavailable_funds[0].text).toBe(TAX_GAINS_COPY.taxUnavailable);
  expect(taxFixtures.surchargeNotIncluded.data.parts[0].estimate.surcharge_notice).toBe("Surcharge is not included.");
});
