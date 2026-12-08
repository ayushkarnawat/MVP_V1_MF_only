import { fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { formatPercent } from "@/lib/format";
import * as navigation from "@/shell/nav/useAppNavigate";
import * as api from "./api";
import * as sectionState from "@/features/individual-fund/components/SectionState";
import ExplorePage from "./ExplorePage";
import { useHomePortfolio } from "./useHomePortfolio";
import { useExploreSection } from "./useExploreSection";
import type { CategoriesResult, HomePortfolio, SearchResult } from "./types";
import type { FundSection } from "@/features/individual-fund/useFundSection";
import { exploreCopy, exploreHomeCopy, exploreHomeV3Copy as copy } from "./exploreCopy";
import categories from "./fixtures/categories_groups.json";
import flags from "./fixtures/categories_flags_on.json";
import watchlist from "./fixtures/watchlist.json";
import portfolio from "./fixtures/home_portfolio.json";
import home from "./fixtures/home.json";
import search from "./fixtures/search.json";

vi.mock("./useHomePortfolio", () => ({ useHomePortfolio: vi.fn() }));
vi.mock("./useExploreSection", () => ({ useExploreSection: vi.fn() }));
const retry = vi.fn(), navigate = vi.fn();
let data: CategoriesResult;
let status: FundSection<CategoriesResult>["status"];
let watchFailed: boolean;
let measurePending: boolean;
function section<T>(data: T): FundSection<T> { return { status: "ready", data, error: null, reason: null, retry }; }
beforeEach(() => {
  vi.restoreAllMocks(); retry.mockClear(); navigate.mockClear();
  data = categories as CategoriesResult; status = "ready"; watchFailed = false; measurePending = false;
  vi.spyOn(navigation, "useAppNavigate").mockReturnValue(navigate);
  vi.spyOn(api, "searchFunds").mockResolvedValue(search as SearchResult);
  vi.spyOn(sectionState, "SectionState");
  vi.mocked(useHomePortfolio).mockReset().mockReturnValue(section(portfolio.ready as HomePortfolio));
  vi.mocked(useExploreSection).mockReset().mockImplementation((path: string) => {
    if (path === "/explore/home") return section(home);
    if (path === "/explore/watchlist") return watchFailed ? { status: "error", data: null, error: new Error("watchlist failed"), reason: null, retry } : section(watchlist);
    if (path.startsWith("/explore/categories?")) {
      if (measurePending && path.includes("measure=ret_1y")) return { status: "loading", data: null, error: null, reason: null, retry };
      return { ...section(data), status, data: status === "ready" ? data : null };
    }
    throw new Error(`Unexpected section path: ${path}`);
  });
});
function mount() { return renderInShell(<ExplorePage />, { path: "/explore" }); }
function noPortfolio() { vi.mocked(useHomePortfolio).mockReturnValue(section(portfolio.no_portfolio as HomePortfolio)); }
function before(a: Element, b: Element) { expect(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy(); }
function hidden() {
  const page = screen.getByTestId("ex-home-page");
  expect(page.querySelector('[data-testid^="ex-score-"], [data-testid^="ex-rank-"]')).toBeNull();
  expect(page).not.toHaveTextContent(/\b(?:scores?|ranks?)\b/i);
}
it("shows the portfolio banner without the subline counters or Learn links", () => {
  mount();
  const banner = screen.getByTestId("ex-home-banner");
  expect(banner).toHaveTextContent(copy.eyebrow); expect(banner).toHaveTextContent(copy.headline);
  expect(banner).not.toHaveTextContent(exploreHomeCopy.subline);
  expect(screen.queryByTestId("ex-home-counters")).toBeNull();
  expect(screen.queryByTestId("ex-home-learn-link")).toBeNull();
  expect(screen.queryByTestId("ex-home-prompt")).toBeNull();
  const context = screen.getByTestId("ex-home-portfolio");
  expect(context).toHaveTextContent(copy.portfolioTitle); expect(context).toHaveTextContent(portfolio.ready.scope_label);
  before(screen.getByTestId("ex-home-top5"), context);
  const chips = within(screen.getByTestId("ex-home-groups")).getAllByRole("button");
  expect(chips.map(chip => chip.textContent)).toEqual(categories.groups.map(group => group.name));
  expect(chips[0]).toHaveAttribute("aria-pressed", "true");
  const cards = screen.getAllByTestId("ex-home-tile");
  expect(cards[0]).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByTestId("ex-home-top5-heading")).toHaveTextContent(categories.rows[0].name);
  expect(screen.queryByText(categories.rows.find(row => row.group === "other")!.name)).toBeNull();
});
it("keeps the empty portfolio banner and puts the prompt before category browsing", () => {
  noPortfolio(); mount();
  const banner = screen.getByTestId("ex-home-banner");
  expect(banner).toHaveTextContent(exploreHomeCopy.subline);
  expect(screen.getByTestId("ex-home-counters")).toHaveTextContent(String(home.fund_houses));
  const prompt = screen.getByTestId("ex-home-prompt");
  expect(banner.nextElementSibling === prompt || banner.nextElementSibling?.contains(prompt)).toBe(true);
  before(prompt, screen.getByTestId("ex-home-groups"));
  before(screen.getByTestId("ex-home-groups"), screen.getByTestId("ex-home-tiles"));
  expect(screen.queryByTestId("ex-home-portfolio")).toBeNull();
  expect(screen.queryByTestId("ex-home-learn-link")).toBeNull();
});
it("reads the default category measure exactly once", () => {
  mount();
  expect(vi.mocked(useExploreSection).mock.calls.filter(([path]) => path.startsWith("/explore/categories?"))).toEqual([["/explore/categories?plan=direct&measure=ret_3y"]]);
  expect(useHomePortfolio).toHaveBeenCalledWith("family");
});
it("switches to the first Debt card and its Top 5", () => {
  mount();
  const group = categories.groups.find(g => g.key === "debt")!;
  fireEvent.click(within(screen.getByTestId("ex-home-groups")).getByRole("button", { name: group.name }));
  const category = categories.rows.find(c => c.group === "debt")!;
  expect(screen.getAllByTestId("ex-home-tile")).toHaveLength(1);
  expect(screen.getByTestId("ex-home-tile")).toHaveTextContent(category.name);
  expect(screen.getByTestId("ex-home-tile")).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByTestId("ex-home-top5-heading")).toHaveTextContent(category.name);
});
it("selects a card and replaces the heading and rows", () => {
  mount(); fireEvent.click(screen.getAllByTestId("ex-home-tile")[1]);
  expect(screen.getAllByTestId("ex-home-tile")[1]).toHaveAttribute("aria-pressed", "true");
  expect(screen.getAllByTestId("ex-home-tile")[0]).toHaveAttribute("aria-pressed", "false");
  expect(screen.getByTestId("ex-home-top5-heading")).toHaveTextContent(categories.rows[1].name);
  expect(screen.getAllByTestId("ex-home-top5-row")).toHaveLength(3);
  expect(screen.getAllByTestId("ex-home-top5-row")[0]).toHaveTextContent(categories.rows[1].top_funds[0].name);
});
it("makes exactly one new category call on a measure click", () => {
  mount();
  const calls = () => vi.mocked(useExploreSection).mock.calls.filter(([path]) => path.startsWith("/explore/categories?"));
  const count = calls().length;
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.measure1y }));
  expect(calls()).toHaveLength(count + 1);
  expect(calls().at(-1)).toEqual(["/explore/categories?plan=direct&measure=ret_1y"]);
  expect(screen.getByTestId("ex-home-top5-heading")).toHaveTextContent(copy.heading.replace("{category}", categories.rows[0].name).replace("{criterion}", copy.criterion1y));
});
it("keeps previous rows visible and marks the Top 5 busy while a measure loads", () => {
  mount(); measurePending = true;
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.measure1y }));
  expect(screen.getByTestId("ex-home-top5")).toHaveAttribute("aria-busy", "true");
  expect(screen.getAllByTestId("ex-home-top5-row")).toHaveLength(5);
  expect(screen.getAllByTestId("ex-home-top5-row")[0]).toHaveTextContent(categories.rows[0].top_funds[0].name);
});
it("shows the watchlist count read from the watchlist endpoint and navigates", () => {
  mount(); expect(useExploreSection).toHaveBeenCalledWith("/explore/watchlist");
  const button = screen.getByTestId("ex-home-watchlist");
  expect(button).toHaveTextContent(copy.watchlistCount.replace("{count}", String(watchlist.rows.length)));
  expect(button.tagName).toBe("A"); expect(button).toHaveAttribute("href", "/explore/watchlist");
});
it("keeps a working watchlist button without a count after a read failure", () => {
  watchFailed = true; mount();
  const button = screen.getByTestId("ex-home-watchlist");
  expect(button.textContent?.trim()).toBe(copy.watchlist);
  expect(button.tagName).toBe("A"); expect(button).toHaveAttribute("href", "/explore/watchlist");
});
it("renders held badges logos category links and position numbers", () => {
  mount();
  expect(screen.getByTestId("ex-home-top5-link")).toHaveAttribute("href", `/explore/categories/${categories.rows[0].key}`);
  for (const [i, row] of screen.getAllByTestId("ex-home-top5-row").entries()) {
    expect(within(row).getByText(String(i+1), { exact: true })).toBeVisible();
    expect(within(row).getByTestId("scheme-logo")).toBeVisible();
    if (i === 0) expect(within(row).getByTestId("ex-held-badge")).toHaveTextContent(exploreCopy.heldBadge);
    else expect(within(row).queryByTestId("ex-held-badge")).toBeNull();
  }
});
it("omits held count lines without a positive count", () => {
  mount(); expect(screen.queryByTestId("ex-home-tile-held")).toBeNull();
});
it("shows the null category average as unavailable", () => {
  mount(); expect(screen.getAllByTestId("ex-home-tile")[1]).toHaveTextContent(`${copy.average} ${formatPercent(null)}`);
});
it("shows the index note after a group switch", () => {
  mount(); fireEvent.click(within(screen.getByTestId("ex-home-groups")).getByRole("button", { name: categories.groups.find(g => g.key === "index_etfs")!.name }));
  expect(screen.getByTestId("ex-home-top5")).toHaveTextContent(copy.indexNote);
});
it("puts the list stale notice above the chips", () => {
  data = { ...data, stale: true }; mount();
  before(screen.getByTestId("ex-state-stale"), screen.getByTestId("ex-home-groups"));
});
it("limits loading to categories and keeps the banner", () => {
  status = "loading"; mount();
  expect(screen.getByTestId("ex-home-banner")).toBeVisible();
  expect(vi.mocked(sectionState.SectionState).mock.calls.map(([props]) => props)).toContainEqual(expect.objectContaining({ status: "loading", label: copy.section }));
});
it.each(["error", "unavailable"] as const)("keeps the empty portfolio prompt when categories are %s", failed => {
  noPortfolio(); status = failed; mount();
  expect(screen.getByTestId("ex-home-banner")).toBeVisible(); expect(screen.getByTestId("ex-home-prompt")).toBeVisible();
  expect(vi.mocked(sectionState.SectionState).mock.calls.map(([props]) => props)).toContainEqual(expect.objectContaining({ status: failed, label: copy.section }));
  if (failed === "error") { fireEvent.click(within(screen.getByRole("alert")).getByRole("button")); expect(retry).toHaveBeenCalledOnce(); }
});
it("shows an empty API group with the proposed copy", () => {
  mount(); fireEvent.click(within(screen.getByTestId("ex-home-groups")).getByRole("button", { name: categories.groups.find(g => g.key === "hybrid")!.name }));
  expect(screen.getByTestId("ex-home-empty")).toHaveTextContent(copy.emptyTitle);
  expect(screen.getByTestId("ex-home-empty")).toHaveTextContent(copy.emptyDescription);
});
it.each([false, true])("hides stored scores and ranks even with populated fields: %s", populated => {
  if (populated) data = flags as CategoriesResult;
  mount(); hidden();
  for (const row of data.rows[0].top_funds) {
    if (row.rank !== null) expect(screen.getByTestId("ex-home-page")).not.toHaveTextContent(String(row.rank));
    if (row.score !== null) expect(screen.getByTestId("ex-home-page")).not.toHaveTextContent(row.score);
  }
  expect(screen.getAllByTestId("ex-home-top5-row")).toHaveLength(5);
});
it("orders keyboard stops as search groups watchlist cards measures and fund links", () => {
  mount();
  const page = screen.getByTestId("ex-home-page");
  const stops = Array.from(page.querySelectorAll<HTMLElement>('a[href], button, input, select, textarea, [tabindex]')).filter(node => node.tabIndex >= 0 && !node.matches(':disabled, [hidden], [aria-hidden=true]'));
  const search = screen.getByPlaceholderText(exploreCopy.searchPlaceholder);
  const groups = within(screen.getByTestId("ex-home-groups")).getAllByRole("button");
  const cards = screen.getAllByTestId("ex-home-tile");
  const measures = screen.getAllByTestId("ex-home-measure");
  const links = screen.getAllByTestId("ex-home-top5-row").map(row => within(row).getByRole("link"));
  expect(stops[0]).toBe(search);
  const indexes = [search, ...groups, screen.getByTestId("ex-home-watchlist"), ...cards, ...measures, ...links].map(node => stops.indexOf(node));
  expect(indexes.every(i => i >= 0)).toBe(true);
  expect(indexes).toEqual([...indexes].sort((a,b) => a-b));
  for (const stop of stops) expect(stop.tabIndex).toBe(0);
});
