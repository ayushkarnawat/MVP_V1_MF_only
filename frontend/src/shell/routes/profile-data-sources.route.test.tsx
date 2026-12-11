import { expect, it } from "vitest";
import { paths } from "../nav/paths";
import { buildRegistry, validateRegistry, withAssetFlags } from "../registry/buildRegistry";
import { resolveRoute } from "../nav/resolve";
import route from "./profile-data-sources.route";
it("registers data sources under Profile with a lazy page", async () => {
  const routes = withAssetFlags(buildRegistry(), { gold: false, real_estate: false });
  expect(route).toMatchObject({ path: paths.dataSources(), parentId: "profile", section: null, scope: "none", status: "live" });
  expect(validateRegistry(routes)).toEqual([]);
  expect(resolveRoute(paths.dataSources(), routes)?.id).toBe(route.id);
  expect((await route.page!()).default).toBeTypeOf("function");
});
