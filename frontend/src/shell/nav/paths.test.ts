import { expect, it } from "vitest";
import { buildRegistry } from "../registry/buildRegistry";
import { paths } from "./paths";
import { resolveRoute } from "./resolve";

const cases = [
  [() => paths.mutualFunds.vault(), "/portfolio/mutual-funds/vault", "portfolio-mutual-funds-vault"],
  [() => paths.mutualFunds.vaultByFolio(), "/portfolio/mutual-funds/vault/by-folio", "portfolio-mutual-funds-vault-by-folio"],
  [() => paths.mutualFunds.vaultPromises(), "/portfolio/mutual-funds/vault/promises", "portfolio-mutual-funds-vault-promises"],
  [() => paths.mutualFunds.taxAndGains(), "/portfolio/mutual-funds/tax-and-gains", "portfolio-mutual-funds-tax-and-gains"],
  [() => paths.mutualFunds.whatIf(), "/portfolio/mutual-funds/what-if", "portfolio-mutual-funds-what-if"],
  [() => paths.root(), "/", "root"],
  [() => paths.home(), "/home", "home"],
  [() => paths.notifications(), "/notifications", "notifications"],
  [() => paths.portfolio(), "/portfolio", "portfolio"],
  [() => paths.equity.root(), "/portfolio/equity", "portfolio-equity"],
  [() => paths.equity.directStocks(), "/portfolio/equity/direct-stocks", "portfolio-equity-direct-stocks"],
  [() => paths.equity.usStocks(), "/portfolio/equity/us-stocks", "portfolio-equity-us-stocks"],
  [() => paths.equity.fdsBonds(), "/portfolio/equity/fds-bonds", "portfolio-equity-fds-bonds"],
  [() => paths.debt(), "/portfolio/debt", "portfolio-debt"],
  [() => paths.gold(), "/portfolio/gold", "portfolio-gold"],
  [() => paths.realEstate(), "/portfolio/real-estate", "portfolio-real-estate"],
  [() => paths.goldHolding("x"), "/portfolio/gold/holdings/x", "portfolio-gold-holding"],
  [() => paths.goldPast(), "/portfolio/gold/past", "portfolio-gold-past"],
  [() => paths.goldAdd(), "/portfolio/gold/add", "portfolio-gold-add"],
  [() => paths.property("x"), "/portfolio/real-estate/properties/x", "portfolio-real-estate-property"],
  [() => paths.realEstateAdd(), "/portfolio/real-estate/add", "portfolio-real-estate-add"],
  [() => paths.others(), "/portfolio/others", "portfolio-others"],
  [() => paths.mutualFunds.root(), "/portfolio/mutual-funds", "portfolio-mutual-funds"],
  [() => paths.mutualFunds.performance(), "/portfolio/mutual-funds/performance", "portfolio-mutual-funds-performance"],
  [() => paths.mutualFunds.allocation(), "/portfolio/mutual-funds/allocation", "portfolio-mutual-funds-allocation"],
  [() => paths.mutualFunds.holdings(), "/portfolio/mutual-funds/holdings", "portfolio-mutual-funds-holdings"],
  [() => paths.mutualFunds.holdingsXray(), "/portfolio/mutual-funds/holdings/x-ray", "portfolio-mutual-funds-holdings-xray"],
  [() => paths.mutualFunds.transactions(), "/portfolio/mutual-funds/transactions", "portfolio-mutual-funds-transactions"],
  [() => paths.mutualFunds.overlap(), "/portfolio/mutual-funds/overlap", "portfolio-mutual-funds-overlap"],
  [() => paths.mutualFunds.taxAndGains(), "/portfolio/mutual-funds/tax-and-gains", "portfolio-mutual-funds-tax-and-gains"],
  [() => paths.mutualFunds.whatIf(), "/portfolio/mutual-funds/what-if", "portfolio-mutual-funds-what-if"],
  [() => paths.mutualFunds.journal(), "/portfolio/mutual-funds/journal", "portfolio-mutual-funds-journal"],
  [() => paths.mutualFunds.analytics(), "/portfolio/mutual-funds/analytics", "portfolio-mutual-funds-analytics"],
  [() => paths.mutualFunds.history(), "/portfolio/mutual-funds/history", "portfolio-mutual-funds-history"],
  [() => paths.mutualFunds.fund("INF123"), "/portfolio/mutual-funds/funds/INF123", "portfolio-mutual-funds-fund"],
  [() => paths.mutualFunds.compare("INF123", "INF456"), "/portfolio/mutual-funds/overlap/compare/INF123/INF456", "portfolio-mutual-funds-overlap-compare"],
  [() => paths.mutualFunds.fundOverlap("INF123"), "/portfolio/mutual-funds/funds/INF123/overlap", "portfolio-mutual-funds-fund-overlap"],
  [() => paths.mutualFunds.fundInsights("INF123"), "/portfolio/mutual-funds/funds/INF123/insights", "portfolio-mutual-funds-fund-insights"],
  [() => paths.explore.root(), "/explore", "explore"],
  [() => paths.explore.search(), "/explore/search", "explore-search"],
  [() => paths.explore.category("flexi_cap"), "/explore/categories/flexi_cap", "explore-category"],
  [() => paths.explore.amc("example_mutual_fund"), "/explore/amcs/example_mutual_fund", "explore-amc"],
  [() => paths.explore.watchlist(), "/explore/watchlist", "explore-watchlist"],
  [() => paths.explore.screener(), "/explore/screener", "explore-screener"],
  [() => paths.explore.compare(), "/explore/compare", "explore-compare"],
  [() => paths.explore.stock("INE0EX000001"), "/explore/stocks/INE0EX000001", "explore-stock"],
  [() => paths.explore.fund("SYN123"), "/explore/funds/SYN123", "explore-fund"],
  [() => paths.explore.methodology(), "/explore/methodology", "explore-methodology"],
  [() => paths.liabilities(), "/liabilities", "liabilities"],
  [() => paths.planning(), "/planning", "planning"],
  [() => paths.scenarios(), "/planning", "planning"],
  [() => paths.profile(), "/profile", "profile"],
  [() => paths.profilePersonal(), "/profile/personal", "profile-personal"],
  [() => paths.profileFamily(), "/profile/family", "profile-family"],
  [() => paths.profileDocuments(), "/profile/documents", "profile-documents"],
  [() => paths.profileConnectedAccounts(), "/profile/connected-accounts", "profile-connected-accounts"],
  [() => paths.profileSettings(), "/profile/settings", "profile-settings"],
  [() => paths.profileNotifications(), "/profile/settings/notifications", "profile-settings-notifications"],
  [() => paths.profilePreferences(), "/profile/settings/preferences", "profile-settings-preferences"],
  [() => paths.profileSecurity(), "/profile/settings/security", "profile-settings-security"],
  [() => paths.profileImportHistory(), "/profile/settings/import-history", "profile-settings-import-history"],
  [() => paths.profileSubscription(), "/profile/subscription", "profile-subscription"],
  [() => paths.profileFolioHealth(), "/profile/folio-health", "profile-folio-health"],
  [() => paths.profileTax(), "/profile/tax", "profile-tax"],
  [() => paths.profileDataPrivacy(), "/profile/data-privacy", "profile-data-privacy"],
  [() => paths.dataSources(), "/profile/data-sources", "profile-data-sources"],
  [() => paths.importHealth(), "/profile/import-health", "profile-import-health"],
  [() => paths.contacts(), "/contacts", "contacts"],
  [() => paths.help(), "/help", "help"],
  [() => paths.import(), "/import", "import"],
] as const;

it.each(cases)("builds the registered destination %s -> %s", (build, expected, id) => {
  expect(build()).toBe(expected);
  expect(resolveRoute(build(), buildRegistry())?.id).toBe(id);
});

it("covers every navigable registry route, including placeholders", () => {
  expect([...new Set(cases.map(([, , id]) => id))].sort())
    .toEqual(buildRegistry().filter(route => route.path !== "*").map(route => route.id).sort());
});

it("encodes scheme ids as one path segment for all three fund builders", () => {
  const id = "INF /?#%";
  expect(paths.mutualFunds.fund(id)).toBe("/portfolio/mutual-funds/funds/INF%20%2F%3F%23%25");
  expect(paths.mutualFunds.fundOverlap(id)).toBe("/portfolio/mutual-funds/funds/INF%20%2F%3F%23%25/overlap");
  expect(paths.mutualFunds.fundInsights(id)).toBe("/portfolio/mutual-funds/funds/INF%20%2F%3F%23%25/insights");
});

it("encodes both scheme ids of the compare path as one segment each", () => {
  expect(paths.mutualFunds.compare("INF /?#%", "B/2")).toBe("/portfolio/mutual-funds/overlap/compare/INF%20%2F%3F%23%25/B%2F2");
});

it("encodes the optional member query and leaves the import pathname unchanged", () => {
  const url = new URL(paths.import("member &/?#"), "https://example.test");
  expect(url.pathname).toBe("/import");
  expect(url.searchParams.get("member")).toBe("member &/?#");
  expect([...url.searchParams.keys()]).toEqual(["member"]);
});

it("encodes Contacts view and fund house as query values", () => {
  const amc = "Alpha & Beacon /?#%";
  const url = new URL(paths.contacts("fund-houses", amc), "https://example.test");
  expect(url.pathname).toBe("/contacts");
  expect(url.searchParams.get("view")).toBe("fund-houses");
  expect(url.searchParams.get("amc")).toBe(amc);
  expect([...url.searchParams.keys()].sort()).toEqual(["amc", "view"]);
  expect(new URL(paths.contacts("fund-houses"), url).searchParams.get("view")).toBe("fund-houses");
});

it("encodes Explore scheme ids as one path segment", () => {
  const path = paths.explore.fund("SYN /?#%");
  expect(path).toBe("/explore/funds/SYN%20%2F%3F%23%25");
  expect(resolveRoute(path, buildRegistry())?.id).toBe("explore-fund");
});


it("encodes Explore category keys as one path segment", () => {
  const path = paths.explore.category("a /?#%");
  expect(path).toBe("/explore/categories/a%20%2F%3F%23%25");
  expect(resolveRoute(path, buildRegistry())?.id).toBe("explore-category");
});

it("encodes stock ISINs as one path segment", () => {
  const path = paths.explore.stock("a /?#%");
  expect(path).toBe("/explore/stocks/a%20%2F%3F%23%25");
  expect(resolveRoute(path, buildRegistry())?.id).toBe("explore-stock");
});
it("builds readable compare queries with individually encoded ids", () => {
  expect(paths.explore.compare(["a", "b", "c"])).toBe("/explore/compare?ids=a,b,c");
  expect(paths.explore.compare(["a /", "b"])).toBe("/explore/compare?ids=a%20%2F,b");
  expect(paths.explore.compare([])).toBe("/explore/compare");
  const pathname = new URL(paths.explore.compare(["a", "b"]), "https://example.test").pathname;
  expect(resolveRoute(pathname, buildRegistry())?.id).toBe("explore-compare");
});
