import { createElement } from "react";
import { render, screen, within } from "@testing-library/react";
import { Compass, Home } from "lucide-react";
import { MemoryRouter } from "react-router";
import { Sidebar } from "../layout/Sidebar";
import { paths } from "../nav/paths";
import { activeRowId, modeOf, resolveRoute } from "../nav/resolve";
import { describe, expect, it } from "vitest";
import { buildRegistry, validateRegistry } from "./buildRegistry";
import type { ShellRoute } from "./types";

// Expanded from contract v1.9 section 4, independently of the route modules.
const urlMap = [
  ["root", "/"],
  ["home", "/home"],
  ["notifications", "/notifications"],
  ["profile-folio-health", "/profile/folio-health"],
  ["portfolio", "/portfolio"],
  ["portfolio-equity", "/portfolio/equity"],
  ["portfolio-equity-direct-stocks", "/portfolio/equity/direct-stocks"],
  ["portfolio-equity-us-stocks", "/portfolio/equity/us-stocks"],
  ["portfolio-equity-fds-bonds", "/portfolio/equity/fds-bonds"],
  ["portfolio-debt", "/portfolio/debt"],
  ["portfolio-gold", "/portfolio/gold"],
  ["portfolio-real-estate", "/portfolio/real-estate"],
  ["portfolio-gold-holding", "/portfolio/gold/holdings/:id"],
  ["portfolio-gold-past", "/portfolio/gold/past"],
  ["portfolio-gold-add", "/portfolio/gold/add"],
  ["portfolio-real-estate-property", "/portfolio/real-estate/properties/:id"],
  ["portfolio-real-estate-add", "/portfolio/real-estate/add"],
  ["portfolio-others", "/portfolio/others"],
  ["portfolio-mutual-funds", "/portfolio/mutual-funds"],
  ["portfolio-mutual-funds-performance", "/portfolio/mutual-funds/performance"],
  ["portfolio-mutual-funds-allocation", "/portfolio/mutual-funds/allocation"],
  ["portfolio-mutual-funds-holdings", "/portfolio/mutual-funds/holdings"],
  ["portfolio-mutual-funds-holdings-xray", "/portfolio/mutual-funds/holdings/x-ray"],
  ["portfolio-mutual-funds-transactions", "/portfolio/mutual-funds/transactions"],
  ["portfolio-mutual-funds-overlap", "/portfolio/mutual-funds/overlap"],
  ["portfolio-mutual-funds-tax-and-gains", "/portfolio/mutual-funds/tax-and-gains"],
  ["portfolio-mutual-funds-what-if", "/portfolio/mutual-funds/what-if"],
  ["portfolio-mutual-funds-vault", "/portfolio/mutual-funds/vault"],
  ["portfolio-mutual-funds-vault-by-folio", "/portfolio/mutual-funds/vault/by-folio"],
  ["portfolio-mutual-funds-vault-promises", "/portfolio/mutual-funds/vault/promises"],
  ["portfolio-mutual-funds-journal", "/portfolio/mutual-funds/journal"],
  ["portfolio-mutual-funds-analytics", "/portfolio/mutual-funds/analytics"],
  ["portfolio-mutual-funds-history", "/portfolio/mutual-funds/history"],
  ["portfolio-mutual-funds-fund", "/portfolio/mutual-funds/funds/:schemeId"],
  ["portfolio-mutual-funds-overlap-compare", "/portfolio/mutual-funds/overlap/compare/:fundA/:fundB"],
  ["portfolio-mutual-funds-fund-overlap", "/portfolio/mutual-funds/funds/:schemeId/overlap"],
  ["portfolio-mutual-funds-fund-insights", "/portfolio/mutual-funds/funds/:schemeId/insights"],
  ["explore", "/explore"],
  ["explore-search", "/explore/search"],
  ["explore-category", "/explore/categories/:categoryKey"],
  ["explore-amc", "/explore/amcs/:amcKey"],
  ["explore-watchlist", "/explore/watchlist"],
  ["explore-screener", "/explore/screener"],
  ["explore-compare", "/explore/compare"],
  ["explore-stock", "/explore/stocks/:isin"],
  ["explore-fund", "/explore/funds/:schemeId"],
  ["explore-methodology", "/explore/methodology"],
  ["liabilities", "/liabilities"],
  ["planning", "/planning"],
  ["profile", "/profile"],
  ["profile-personal", "/profile/personal"],
  ["profile-family", "/profile/family"],
  ["profile-documents", "/profile/documents"],
  ["profile-connected-accounts", "/profile/connected-accounts"],
  ["profile-settings", "/profile/settings"],
  ["profile-settings-notifications", "/profile/settings/notifications"],
  ["profile-settings-preferences", "/profile/settings/preferences"],
  ["profile-settings-security", "/profile/settings/security"],
  ["profile-settings-import-history", "/profile/settings/import-history"],
  ["profile-subscription", "/profile/subscription"],
  ["profile-tax", "/profile/tax"],
  ["profile-data-privacy", "/profile/data-privacy"],
  ["profile-data-sources", "/profile/data-sources"],
  ["profile-import-health", "/profile/import-health"],
  ["contacts", "/contacts"],
  ["help", "/help"],
  ["import", "/import"],
  ["not-found", "*"],
];

function page(overrides: Partial<ShellRoute> = {}): ShellRoute {
  return {
    id: "leaf", path: "/leaf", label: "Leaf", title: "Leaf", icon: Home,
    section: null, order: 1, layout: "app", scope: "none", status: "placeholder",
    page: async () => ({ default: () => null }), ...overrides,
  };
}

function group(overrides: Partial<ShellRoute> = {}): ShellRoute {
  return page({ id: "group", path: "/group", kind: "group", page: undefined,
    redirectTo: "/leaf", status: "live", ...overrides });
}

describe("contract v1.9 registry", () => {
  it("has exactly one route file for every URL-map id and path", () => {
    expect(buildRegistry().map(({ id, path }) => [id, path]).sort())
      .toEqual([...urlMap].sort());
  });

  it("registers Contacts as a live family-scoped footer page between Profile and Help", () => {
    expect(buildRegistry().find(route => route.id === "contacts")).toMatchObject({
      path: "/contacts", label: "Contacts", section: "footer", order: 1.5, scope: "family-or-member", layout: "app", status: "live",
    });
    expect(buildRegistry().find(route => route.id === "contacts")?.page).toBeTypeOf("function");
  });

  it("registers X-Ray as a live scoped Holdings child using the same page", async () => {
    const routes = buildRegistry();
    const xray = routes.find(route => route.id === "portfolio-mutual-funds-holdings-xray");
    const holdings = routes.find(route => route.id === "portfolio-mutual-funds-holdings");
    expect(xray).toMatchObject({ path: "/portfolio/mutual-funds/holdings/x-ray", parentId: "portfolio-mutual-funds", scope: "family-or-member", layout: "app", status: "live", section: null });
    expect(xray?.page).toBeTypeOf("function");
    expect((await xray!.page!()).default).toBe((await holdings!.page!()).default);
  });

  it("test_explore_row_between_portfolio_and_liabilities", () => {
    const routes = buildRegistry();
    expect(routes.filter(route => route.section === "main").map(({ id, order }) => [id, order]))
      .toEqual([["home", 1], ["portfolio", 2], ["explore", 3], ["liabilities", 4], ["planning", 5]]);
    expect(routes.find(route => route.id === "explore")).toMatchObject({
      path: "/explore", label: "Explore", icon: Compass, section: "main", order: 3,
      layout: "app", scope: "family-or-member", status: "live", title: "Explore",
    });
  });

  it("test_explore_paths_resolve", () => {
    const routes = buildRegistry();
    for (const [path, id] of [
      [paths.explore.root(), "explore"],
      [paths.explore.search(), "explore-search"],
      [paths.explore.category("flexi_cap"), "explore-category"],
      [paths.explore.amc("example_mutual_fund"), "explore-amc"],
      [paths.explore.watchlist(), "explore-watchlist"],
      [paths.explore.screener(), "explore-screener"],
      [paths.explore.compare(), "explore-compare"],
      [paths.explore.stock("INE0EX000001"), "explore-stock"],
      [paths.explore.fund("SYN123"), "explore-fund"],
      [paths.explore.methodology(), "explore-methodology"],
    ]) {
      expect(resolveRoute(path, routes)?.id).toBe(id);
      expect(activeRowId(path, routes)).toBe("explore");
    }
  });

  it("test_unique_ids_and_lazy_pages", async () => {
    const routes = buildRegistry();
    expect(new Set(routes.map(route => route.id)).size).toBe(routes.length);
    const { default: PlaceholderPage } = await import("../layout/PlaceholderPage");
    // Search results after Enter stay the hidden placeholder (owner, 7 Dec); every other Explore page is live (X4 integration, F12).
    const explore = await import("../../features/explore/ExplorePage");
    const category = await import("../../features/explore/CategoryPage");
    const amc = await import("../../features/explore/AmcPage");
    const screener = await import("../../features/explore/ScreenerPage");
    const compare = await import("../../features/explore/FundComparePage");
    const stock = await import("../../features/explore/StockFundsPage");
    const watchlist = await import("../../features/explore/WatchlistPage");
    const fund = await import("../../features/explore/ExploreFundPage");
    const methodology = await import("../../features/explore/components/MethodologyPage");
    for (const [id, status, component] of [
      ["explore", "live", explore.ExplorePage],
      ["explore-search", "placeholder", PlaceholderPage],
      ["explore-fund", "live", fund.ExploreFundPage],
      ["explore-category", "live", category.CategoryPage],
      ["explore-amc", "live", amc.AmcPage],
      ["explore-watchlist", "live", watchlist.default],
      ["explore-screener", "live", screener.default],
      ["explore-compare", "live", compare.default],
      ["explore-stock", "live", stock.default],
      ["explore-methodology", "live", methodology.MethodologyPage],
    ] as const) {
      const route = routes.find(route => route.id === id);
      expect(route).toBeDefined();
      expect(route).toMatchObject({ layout: "app", scope: "family-or-member", status });
      if (id !== "explore") expect(route).toMatchObject({ section: null, parentId: "explore" });
      expect(route?.page).toBeTypeOf("function");
      expect((await route!.page!()).default).toBe(component);
    }
  });

  it("test_sidebar_stays_in_main_mode_under_explore", () => {
    for (const path of ["/explore", "/explore/search", "/explore/funds/SYN123", "/explore/categories/flexi_cap", "/explore/amcs/example_mutual_fund", "/explore/watchlist", "/explore/screener", "/explore/compare", "/explore/stocks/INE0EX000001", "/explore/methodology"]) {
      expect(modeOf(path)).toBe("main");
      const view = render(createElement(MemoryRouter, { initialEntries: [path] },
        createElement(Sidebar, { pathname: path })));
      const nav = screen.getByRole("navigation", { name: "Main navigation" });
      for (const label of ["Home", "Portfolio", "Explore", "Liabilities", "Planning"]) {
        expect(within(nav).getByText(label)).toBeInTheDocument();
      }
      expect(within(nav).queryByText("Back")).not.toBeInTheDocument();
      expect(within(nav).queryByText("Equity")).not.toBeInTheDocument();
      const active = nav.querySelectorAll('[aria-current="page"]');
      expect(active).toHaveLength(1);
      expect(active[0]).toHaveTextContent("Explore");
      view.unmount();
    }
  });

  it("accepts the real registry", () => {
    expect(validateRegistry(buildRegistry())).toEqual([]);
  });

  it("sorts injected modules by main, portfolio, footer, null and then order", () => {
    const routes = buildRegistry({
      "../routes/hidden.route.tsx": { default: page({ id: "hidden", section: null, order: 0 }) },
      "../routes/footer.route.tsx": { default: page({ id: "footer", section: "footer", order: 0 }) },
      "../routes/second.route.tsx": { default: page({ id: "second", section: "main", order: 2 }) },
      "../routes/portfolio.route.tsx": { default: page({ id: "portfolio", section: "portfolio", order: 0 }) },
      "../routes/first.route.tsx": { default: page({ id: "first", section: "main", order: 1 }) },
    });
    expect(routes.map(route => route.id)).toEqual(["first", "second", "portfolio", "footer", "hidden"]);
  });

  it("keeps Equity's redirect and the four child rows", () => {
    const routes = buildRegistry();
    expect(routes.find(route => route.id === "portfolio-equity")).toMatchObject({
      kind: "group", redirectTo: "/portfolio/mutual-funds",
    });
    expect(routes.find(route => route.id === "portfolio-equity")?.page).toBeUndefined();
    expect(routes.filter(route => route.parentId === "portfolio-equity").map(route => route.id))
      .toEqual(["portfolio-equity-direct-stocks", "portfolio-mutual-funds", "portfolio-equity-us-stocks", "portfolio-equity-fds-bonds"]);
  });

  it("keeps Planning live and Profile a non-scoped redirect", () => {
    const routes = buildRegistry();
    expect(routes.find(route => route.id === "planning")).toMatchObject({ path: "/planning", status: "live", scope: "none" });
    expect(routes.find(route => route.id === "planning")?.redirectTo).toBeUndefined();
    expect(routes.find(route => route.id === "profile")).toMatchObject({ redirectTo: "/profile/personal", scope: "none", status: "live" });
    expect(routes.filter(route => route.id.startsWith("profile")).every(route => route.scope === "none")).toBe(true);
    expect(routes.find(route => route.id === "profile-settings-import-history")?.parentId).toBe("profile-settings");
  });

  it("uses the contract's menu labels, icons, ordering and mode override", () => {
    const routes = buildRegistry();
    expect(routes.filter(route => route.section === "main").map(route => route.label))
      .toEqual(["Home", "Portfolio", "Explore", "Liabilities", "Planning"]);
    expect(routes.filter(route => route.section === "footer").map(route => route.label))
      .toEqual(["Profile", "Contacts", "Help & Support"]);
    expect(routes.find(route => route.id === "portfolio")?.modeLabel).toBe("Investments");
    expect(routes.find(route => route.id === "portfolio")?.modeIcon).toBeTruthy();
    for (const route of routes.filter(route => route.section !== null)) {
      expect(route.label.trim()).not.toBe("");
      expect(route.icon).toBeTruthy();
    }
    expect(routes.find(route => route.id === "import")?.layout).toBe("focus");
    expect(routes.filter(route => route.id !== "import").every(route => route.layout === "app")).toBe(true);
  });

  it("resolves every lazy page to a default component", async () => {
    for (const route of buildRegistry()) {
      if (route.page) expect(typeof (await route.page()).default).toBe("function");
    }
  });

  it("renders the supplied route title in each page stub", async () => {
    const { default: PlaceholderPage } = await import("../layout/PlaceholderPage");
    const { default: NotFoundPage } = await import("../layout/NotFoundPage");
    const view = render(createElement(PlaceholderPage, { title: "Mutual Funds" }));
    expect(screen.getByRole("heading", { name: "Mutual Funds" })).toBeInTheDocument();
    view.unmount();
    render(createElement(NotFoundPage, { title: "Page not found" }));
    expect(screen.getByRole("heading", { name: "Page not found" })).toBeInTheDocument();
  });

  // Runs S2.4 and I1 must enable the destinations before shell switch-on.
  it("requires every group redirect target to be live by switch-on", () => {
    const routes = buildRegistry();
    for (const route of routes.filter(route => route.kind === "group")) {
      expect(routes.find(target => target.path === route.redirectTo)?.status).toBe("live");
    }
  });
});

describe("registry validation", () => {
  it("catches redirect cycles, missing targets and duplicate paths the way the router sees them", () => {
    const a = page({ id: "a", path: "/a", redirectTo: "/b/", page: undefined });
    const b = page({ id: "b", path: "/b", redirectTo: "/a", page: undefined });
    expect(validateRegistry([a, b]).some(error => error.includes("Redirect cycle"))).toBe(true);
    const lost = page({ id: "lost", path: "/lost", redirectTo: "/hmoe", page: undefined });
    expect(validateRegistry([lost])).toContain("Missing redirect target /hmoe for route lost");
    expect(validateRegistry([page({ id: "x", path: "/home" }), page({ id: "y", path: "/Home/" })])).toContain("Duplicate route path: /Home/");
  });

  it("rejects a duplicate id", () => {
    expect(validateRegistry([page(), page({ path: "/other" })])).toContain("Duplicate route id: leaf");
  });

  it("rejects a duplicate path", () => {
    expect(validateRegistry([page(), page({ id: "other" })])).toContain("Duplicate route path: /leaf");
  });

  it("rejects an id that differs from its file stem", () => {
    const routes = buildRegistry({ "../routes/other.route.tsx": { default: page() } });
    expect(validateRegistry(routes)).toContain("Route id leaf does not match file stem other");
  });

  it("rejects a missing parent", () => {
    expect(validateRegistry([page({ parentId: "missing" })])).toContain("Missing parent missing for route leaf");
  });

  it("rejects a group without children", () => {
    expect(validateRegistry([group(), page()])).toContain("Group group has no children");
  });

  it("rejects a group with a page", () => {
    expect(validateRegistry([group({ page: page().page }), page({ parentId: "group" })]))
      .toContain("Group group must not have a page");
  });

  it("rejects a group without a redirect", () => {
    expect(validateRegistry([group({ redirectTo: undefined }), page({ parentId: "group" })]))
      .toContain("Group group needs a redirect target");
  });

  it("rejects a group redirect whose target route is missing", () => {
    expect(validateRegistry([group({ redirectTo: "/missing" }), page({ parentId: "group" })]))
      .toContain("Missing redirect target /missing for group group");
  });

  it("rejects a group redirect to another group", () => {
    expect(validateRegistry([group({ redirectTo: "/other" }), group({ id: "other", path: "/other" }), page({ parentId: "group" })]))
      .toContain("Group group must redirect to a non-group route");
  });

  it("accepts a group redirect to a placeholder page in PR 1", () => {
    expect(validateRegistry([group(), page({ parentId: "group" })])).toEqual([]);
  });

  it("rejects a direct redirect loop", () => {
    expect(validateRegistry([page({ page: undefined, redirectTo: "/leaf" })]))
      .toContain("Redirect cycle at route leaf");
  });

  it("rejects an indirect redirect loop including a group", () => {
    expect(validateRegistry([group(), page({ parentId: "group", page: undefined, redirectTo: "/group" })]))
      .toContain("Redirect cycle at route group");
  });

  it("accepts an acyclic redirect chain", () => {
    expect(validateRegistry([page({ id: "start", path: "/start", page: undefined, redirectTo: "/leaf" }), page()])).toEqual([]);
  });

  it("rejects a live route with no page or redirect", () => {
    expect(validateRegistry([page({ status: "live", page: undefined })]))
      .toContain("Live route leaf needs a page or redirect");
  });

  it("rejects a non-group placeholder with no page or redirect", () => {
    expect(validateRegistry([page({ page: undefined })])).toContain("Route leaf needs a page or redirect");
  });

  it("rejects a placeholder without a title", () => {
    expect(validateRegistry([page({ title: " " })])).toContain("Placeholder route leaf needs a title");
  });

  it("reports an omitted placeholder title instead of throwing", () => {
    const { title: _title, ...withoutTitle } = page();
    expect(validateRegistry([withoutTitle as ShellRoute])).toContain("Placeholder route leaf needs a title");
  });

  it("rejects a menu route without a label", () => {
    expect(validateRegistry([page({ section: "main", label: " " })])).toContain("Menu route leaf needs a label");
  });

  it("reports an omitted menu label instead of throwing", () => {
    const { label: _label, ...withoutLabel } = page({ section: "main" });
    expect(validateRegistry([withoutLabel as ShellRoute])).toContain("Menu route leaf needs a label");
  });

  it("rejects a menu route without an icon", () => {
    const invalid = { ...page({ section: "footer" }), icon: undefined } as unknown as ShellRoute;
    expect(validateRegistry([invalid])).toContain("Menu route leaf needs an icon");
  });
});
