import { fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import * as navigation from "@/shell/nav/useAppNavigate";
import type { HomePortfolioReady, HomePortfolioPending, SearchResult } from "./types";
import { useHomePortfolio } from "./useHomePortfolio";
import portfolioFixtures from "./fixtures/home_portfolio.json";
import * as sectionState from "@/features/individual-fund/components/SectionState";
import * as api from "./api";
import ExplorePage from "./ExplorePage";
import { exploreCopy, exploreHomeCopy } from "./exploreCopy";
import { formatDate } from "./exploreFormat";
import home from "./fixtures/home.json";
import search from "./fixtures/search.json";
import { useExploreSection } from "./useExploreSection";

vi.mock("./useHomePortfolio", () => ({ useHomePortfolio: vi.fn() }));
vi.mock("./useExploreSection", () => ({ useExploreSection: vi.fn() }));

const retry = vi.fn();
const portfolio = portfolioFixtures as { ready: HomePortfolioReady; no_portfolio: HomePortfolioPending; not_ready: HomePortfolioPending };
const navigate = vi.fn();

beforeEach(() => {
  vi.restoreAllMocks();
  retry.mockClear();
  navigate.mockClear();
  vi.spyOn(navigation, "useAppNavigate").mockReturnValue(navigate);
  vi.mocked(useHomePortfolio).mockReset().mockReturnValue({ status: "ready", data: portfolio.ready, error: null, reason: null, retry });
  vi.mocked(useExploreSection).mockReset().mockReturnValue({ status: "ready", data: home, error: null, reason: null, retry });
  vi.spyOn(api, "searchFunds").mockResolvedValue(search as SearchResult);
  vi.spyOn(sectionState, "SectionState");
});

function renderPage(openImport = vi.fn()) {
  return renderInShell(<ExplorePage />, { path: "/explore", openImport });
}

function bannerAndSearch() {
  const banner = screen.getByTestId("ex-home-banner");
  expect(banner).toHaveTextContent(exploreHomeCopy.eyebrow);
  expect(banner).toHaveTextContent(exploreHomeCopy.headline);
  expect(banner).toHaveTextContent(exploreHomeCopy.subline);
  expect(within(banner).getByPlaceholderText(exploreCopy.searchPlaceholder)).toBeVisible();
}

function counters() {
  const counters = screen.getByTestId("ex-home-counters");
  expect(counters).toHaveTextContent(String(home.fund_houses));
  expect(counters).toHaveTextContent(exploreHomeCopy.fundHouses);
  expect(counters).toHaveTextContent(String(home.categories));
  expect(counters).toHaveTextContent(exploreHomeCopy.categories);
  expect(counters).toHaveTextContent(exploreHomeCopy.daily);
  expect(counters).toHaveTextContent(exploreHomeCopy.pricesAsOf(formatDate(home.latest_price_date)));
}

it("shows the banner counters portfolio and learn links when holdings exist", () => {
  renderPage();
  expect(screen.getByTestId("ex-home-page")).toBeVisible();
  bannerAndSearch();
  counters();
  expect(screen.getByTestId("ex-home-portfolio")).toBeVisible();
  expect(screen.getByRole("heading", { name: exploreCopy.learn })).toBeVisible();
  expect(screen.getAllByTestId("ex-home-learn-link")).toHaveLength(3);
  expect(screen.queryByTestId("ex-home-prompt")).toBeNull();
  expect(screen.getByRole("heading", { name: exploreCopy.learn })
    .compareDocumentPosition(screen.getByTestId("ex-home-portfolio")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

it("puts the statement prompt in the first section after the search banner when holdings are absent", () => {
  vi.mocked(useHomePortfolio).mockReturnValue({ status: "ready", data: portfolio.no_portfolio, error: null, reason: null, retry });
  renderPage();
  bannerAndSearch();
  counters();
  const banner = screen.getByTestId("ex-home-banner");
  const prompt = screen.getByTestId("ex-home-prompt");
  expect(banner.compareDocumentPosition(prompt) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(banner.nextElementSibling === prompt || banner.nextElementSibling?.contains(prompt)).toBe(true);
  const learn = screen.getByRole("heading", { name: exploreCopy.learn });
  expect(prompt.compareDocumentPosition(learn) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(screen.getAllByTestId("ex-home-learn-link")).toHaveLength(3);
  expect(screen.queryByTestId("ex-home-portfolio")).toBeNull();
});

it("reads scoped stored portfolio through useHomePortfolio", () => {
  renderPage();
  expect(useHomePortfolio).toHaveBeenCalledWith("family");
  expect(useExploreSection).toHaveBeenCalledWith("/explore/home");
});

it("uses the selected member scope for the stored portfolio", () => {
  const memberId = "00000000-0000-0000-0000-000000000201";
  renderInShell(<ExplorePage />, { path: "/explore", scope: { viewMode: "member", memberId } });
  expect(useHomePortfolio).toHaveBeenCalledWith(memberId);
});

it("makes the search the first focus stop", () => {
  renderPage();
  const page = screen.getByTestId("ex-home-page");
  const stops = Array.from(page.querySelectorAll<HTMLElement>('a[href], button, input, select, textarea, [tabindex]'))
    .filter(node => node.tabIndex >= 0 && !node.matches(":disabled, [hidden], [aria-hidden=true]"));
  const search = screen.getByPlaceholderText(exploreCopy.searchPlaceholder);
  expect(stops[0]).toBe(search);
  expect(stops.every(node => node.tabIndex === 0)).toBe(true);
  search.focus();
  expect(search).toHaveFocus();
});

it("shows the shared loading state only inside the portfolio section", () => {
  vi.mocked(useHomePortfolio).mockReturnValue({ status: "loading", data: null, error: null, reason: null, retry });
  renderPage();
  bannerAndSearch();
  counters();
  const portfolio = screen.getByTestId("ex-home-portfolio");
  expect(within(portfolio).getByRole("status")).toBeVisible();
  expect(screen.getAllByRole("status")).toHaveLength(1);
  expect(vi.mocked(sectionState.SectionState).mock.calls.map(([props]) => props))
    .toContainEqual(expect.objectContaining({ status: "loading", label: exploreCopy.portfolioContext }));
  expect(screen.queryByTestId("ex-home-prompt")).toBeNull();
});

it("keeps the banner and counters visible when the portfolio section fails and retries that section", () => {
  vi.mocked(useHomePortfolio).mockReturnValue({ status: "error", data: null, error: new Error("portfolio unavailable"), reason: null, retry });
  renderPage();
  bannerAndSearch();
  counters();
  const portfolio = screen.getByTestId("ex-home-portfolio");
  expect(within(portfolio).getByRole("alert")).toBeVisible();
  expect(screen.getAllByRole("alert")).toHaveLength(1);
  expect(vi.mocked(sectionState.SectionState).mock.calls.map(([props]) => props))
    .toContainEqual(expect.objectContaining({ status: "error", label: exploreCopy.portfolioContext }));
  fireEvent.click(within(portfolio).getByRole("button"));
  expect(retry).toHaveBeenCalledTimes(1);
  expect(screen.queryByTestId("ex-home-prompt")).toBeNull();
});

it("leaves the counter region empty while home facts are pending", () => {
  vi.mocked(useExploreSection).mockReturnValue({ status: "loading", data: null, error: null, reason: null, retry });
  renderPage();
  bannerAndSearch();
  expect(screen.getByTestId("ex-home-counters")).toBeEmptyDOMElement();
  expect(screen.getByTestId("ex-home-portfolio")).toBeVisible();
});

it("leaves the counter region empty when home facts fail", () => {
  vi.mocked(useExploreSection).mockReturnValue({ status: "error", data: null, error: new Error("facts unavailable"), reason: null, retry });
  renderPage();
  bannerAndSearch();
  expect(screen.getByTestId("ex-home-counters")).toBeEmptyDOMElement();
  expect(screen.getByTestId("ex-home-portfolio")).toBeVisible();
});

it("omits the daily price claim when no latest price date exists", () => {
  vi.mocked(useExploreSection).mockReturnValue({ status: "ready", data: { ...home, latest_price_date: null }, error: null, reason: null, retry });
  renderPage();
  const counters = screen.getByTestId("ex-home-counters");
  expect(counters).toHaveTextContent(String(home.fund_houses));
  expect(counters).toHaveTextContent(String(home.categories));
  expect(counters).not.toHaveTextContent(exploreHomeCopy.daily);
  expect(counters).not.toHaveTextContent(formatDate(home.as_of));
});

it("updates the counters from returned facts rather than the drawing numbers", () => {
  const facts = { ...home, fund_houses: home.fund_houses + 2, categories: home.categories + 3, latest_price_date: "2026-11-05" };
  vi.mocked(useExploreSection).mockReturnValue({ status: "ready", data: facts, error: null, reason: null, retry });
  renderPage();
  const counters = screen.getByTestId("ex-home-counters");
  expect(counters).toHaveTextContent(String(facts.fund_houses));
  expect(counters).toHaveTextContent(String(facts.categories));
  expect(counters).toHaveTextContent(exploreHomeCopy.pricesAsOf(formatDate(facts.latest_price_date)));
  expect(counters).not.toHaveTextContent(formatDate(home.latest_price_date));
});

it("renders all learn links as inert links without navigation", () => {
  renderPage();
  const links = screen.getAllByTestId("ex-home-learn-link");
  expect(links).toHaveLength(3);
  for (const [index, link] of links.entries()) {
    expect(link).toHaveRole("link");
    expect(link).toHaveAttribute("aria-disabled", "true");
    expect(link).not.toHaveAttribute("href");
    expect(link).toHaveTextContent(exploreHomeCopy.learnLinks[index].title);
    expect(link).toHaveTextContent(exploreHomeCopy.learnLinks[index].kind);
    fireEvent.click(link);
    fireEvent.keyDown(link, { key: "Enter" });
    expect(screen.getByTestId("ex-home-page")).toBeVisible();
  }
  expect(navigate).not.toHaveBeenCalled();
});

it("opens the existing import flow from the empty portfolio prompt", () => {
  vi.mocked(useHomePortfolio).mockReturnValue({ status: "ready", data: portfolio.no_portfolio, error: null, reason: null, retry });
  const openImport = vi.fn();
  renderPage(openImport);
  fireEvent.click(screen.getByRole("button", { name: new RegExp(exploreHomeCopy.unlock) }));
  expect(openImport).toHaveBeenCalledExactlyOnceWith();
});

it("contains no score rank or report card text in either portfolio state", () => {
  const rendered = renderPage();
  expect(screen.getByTestId("ex-home-page")).not.toHaveTextContent(/\b(?:scores?|ranks?)\b|report[ -]?card/i);
  rendered.unmount();
  vi.mocked(useHomePortfolio).mockReturnValue({ status: "ready", data: portfolio.no_portfolio, error: null, reason: null, retry });
  renderPage();
  expect(screen.getByTestId("ex-home-page")).not.toHaveTextContent(/\b(?:scores?|ranks?)\b|report[ -]?card/i);
});

it("shows the still analysing line without a portfolio section or statement prompt", () => {
  vi.mocked(useHomePortfolio).mockReturnValue({ status: "ready", data: portfolio.not_ready, error: null, reason: null, retry });
  renderPage();
  bannerAndSearch();
  counters();
  expect(screen.getByText(exploreCopy.fitMessages.stillAnalysing)).toBeVisible();
  expect(screen.queryByTestId("ex-home-portfolio")).toBeNull();
  expect(screen.queryByTestId("ex-home-prompt")).toBeNull();
  expect(screen.getByTestId("ex-home-page")).not.toHaveTextContent(/\b(?:scores?|ranks?)\b|report[ -]?card/i);
});

it("renders the page headline as the only h1 and the banner heading as an h2", () => {
  renderPage();
  const h1s = screen.getAllByRole("heading", { level: 1 });
  expect(h1s).toHaveLength(1);
  expect(h1s[0]).toHaveTextContent(exploreHomeCopy.headline);
  const banner = screen.getByTestId("ex-home-banner");
  expect(within(banner).getByRole("heading", { level: 2, name: exploreHomeCopy.headline })).toBeVisible();
  expect(screen.getByRole("region", { name: exploreHomeCopy.headline })).toBe(banner);
  expect(screen.getByRole("group")).toBe(screen.getByTestId("ex-home-counters"));
});

it("shows the price date footer after the portfolio region when facts are ready", () => {
  renderPage();
  const footer = screen.getByTestId("ex-home-footer");
  expect(footer).toHaveTextContent(exploreHomeCopy.footer(formatDate(home.latest_price_date)));
  expect(screen.getByTestId("ex-home-portfolio").compareDocumentPosition(footer) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

it("hides the footer without a price date, without ready facts, or in the no portfolio state", () => {
  vi.mocked(useExploreSection).mockReturnValue({ status: "ready", data: { ...home, latest_price_date: null }, error: null, reason: null, retry });
  const first = renderPage();
  expect(screen.queryByTestId("ex-home-footer")).toBeNull();
  first.unmount();
  vi.mocked(useExploreSection).mockReturnValue({ status: "loading", data: null, error: null, reason: null, retry });
  const second = renderPage();
  expect(screen.queryByTestId("ex-home-footer")).toBeNull();
  second.unmount();
  vi.mocked(useExploreSection).mockReturnValue({ status: "ready", data: home, error: null, reason: null, retry });
  vi.mocked(useHomePortfolio).mockReturnValue({ status: "ready", data: portfolio.no_portfolio, error: null, reason: null, retry });
  renderPage();
  expect(screen.queryByTestId("ex-home-footer")).toBeNull();
});

it("opens the import flow for the selected member from the empty portfolio prompt", () => {
  const memberId = "00000000-0000-0000-0000-000000000201";
  vi.mocked(useHomePortfolio).mockReturnValue({ status: "ready", data: portfolio.no_portfolio, error: null, reason: null, retry });
  const openImport = vi.fn();
  renderInShell(<ExplorePage />, { path: "/explore", openImport, scope: { viewMode: "member", memberId } });
  fireEvent.click(screen.getByTestId("ex-home-prompt"));
  expect(openImport).toHaveBeenCalledExactlyOnceWith(memberId);
});
