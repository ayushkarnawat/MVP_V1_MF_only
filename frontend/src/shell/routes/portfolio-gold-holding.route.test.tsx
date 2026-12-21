import { expect, it } from "vitest";
import { buildRegistry, validateRegistry, withAssetFlags } from "../registry/buildRegistry";
import { paths } from "../nav/paths";
import { activeRowId, resolveRoute } from "../nav/resolve";

it("registers holding and past pages with encoded helpers and the Gold sidebar parent", async () => {
  const routes = buildRegistry();
  expect(validateRegistry(routes)).toEqual([]);
  expect(paths.goldHolding("a/b")).toBe("/portfolio/gold/holdings/a%2Fb");
  for (const [id, path] of [["portfolio-gold-holding", paths.goldHolding("holding-1")], ["portfolio-gold-past", paths.goldPast()]]) {
    const route = resolveRoute(path, routes)!;
    expect(route).toMatchObject({ id, section: null, parentId: "portfolio-gold", layout: "app", scope: "family-or-member", status: "live" });
    expect(activeRowId(path, routes)).toBe("portfolio-gold");
    expect((await route.page!()).default).toBeTypeOf("function");
  }
});
it("gates both deep links with the existing gold flag", () => {
  for (const gold of [true, false]) {
    const routes = withAssetFlags(buildRegistry(), { gold });
    for (const path of [paths.goldHolding("holding-1"), paths.goldPast()]) {
      const route = resolveRoute(path, routes)!;
      expect(route.status).toBe(gold ? "live" : "placeholder");
      expect(route.redirectTo).toBe(gold ? undefined : paths.portfolio());
      expect(Boolean(route.page)).toBe(gold);
    }
  }
});
