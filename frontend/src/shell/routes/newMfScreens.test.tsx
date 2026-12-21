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

it("registers both Vault views as live scoped pages and adds its tab", () => {
  expect(TAB_DEFS.find(tab => tab.id === "vault")).toMatchObject({ label: "Vault", subtitle: "Your mutual fund documents: official statements, your uploads, and documents we create." });
  for (const path of ["/portfolio/mutual-funds/vault", "/portfolio/mutual-funds/vault/by-folio"]) {
    expect(buildRegistry().find(route => route.path === path)).toMatchObject({ status: "live", scope: "family-or-member", parentId: "portfolio-mutual-funds" });
  }
  expect(paths.mutualFunds.vault()).toBe("/portfolio/mutual-funds/vault");
  expect(paths.mutualFunds.vaultByFolio()).toBe("/portfolio/mutual-funds/vault/by-folio");
});
