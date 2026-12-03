import { expect, it } from "vitest";
import { buildRegistry } from "../registry/buildRegistry";
import { paths } from "../nav/paths";
import { TAB_DEFS } from "../../features/mutual-funds/frame/MutualFundsFrame";

it("registers Tax & Gains and What-If as live scoped pages after Overlap", async () => {
  const tabs = TAB_DEFS.map(tab => tab.id);
  expect(tabs.slice(tabs.indexOf("overlap") + 1, tabs.indexOf("overlap") + 3)).toEqual(["tax-and-gains", "what-if"]);
  for (const slug of ["tax-and-gains", "what-if"]) {
    const route = buildRegistry().find(route => route.path === `/portfolio/mutual-funds/${slug}`);
    expect(route).toMatchObject({ status: "live", scope: "family-or-member", parentId: "portfolio-mutual-funds" });
    expect(typeof (await route!.page!()).default).toBe("function");
  }
  expect(paths.mutualFunds.taxAndGains()).toBe("/portfolio/mutual-funds/tax-and-gains");
  expect(paths.mutualFunds.whatIf({ sell: "a /?&" })).toBe("/portfolio/mutual-funds/what-if?sell=a%20%2F%3F%26");
});
