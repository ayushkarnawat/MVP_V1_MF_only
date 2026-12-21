import { expect, it } from "vitest";
import { paths } from "../nav/paths";
import { activeRowId, resolveRoute } from "../nav/resolve";
import { buildRegistry, validateRegistry } from "../registry/buildRegistry";
import route from "./portfolio-gold-add.route";

it("registers a lazy gold add page under the gold sidebar row", async () => {
  const routes = buildRegistry();
  expect(route).toMatchObject({ id: "portfolio-gold-add", path: paths.goldAdd(), parentId: "portfolio-gold", section: null, status: "live", scope: "family-or-member" });
  expect(validateRegistry(routes)).toEqual([]);
  expect(resolveRoute("/portfolio/gold/add", routes)?.id).toBe(route.id);
  expect(activeRowId("/portfolio/gold/add", routes)).toBe("portfolio-gold");
  expect((await route.page!()).default).toBeTypeOf("function");
});
