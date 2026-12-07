import { fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import * as navigation from "@/shell/nav/useAppNavigate";
import { fixture } from "@/features/home/fixtures";
import type { SummaryResponse } from "@/features/home/types";
import type { SearchResult } from "./types";
import { useHomeSection } from "@/features/home/useHomeSection";
import * as homeApi from "@/features/home/api";
import * as sectionState from "@/features/individual-fund/components/SectionState";
import * as api from "./api";
import ExplorePage from "./ExplorePage";
import { exploreCopy, exploreHomeCopy } from "./exploreCopy";
import { formatDate } from "./exploreFormat";
import home from "./fixtures/home.json";
import search from "./fixtures/search.json";
import { useExploreSection } from "./useExploreSection";

vi.mock("@/features/home/useHomeSection", () => ({ useHomeSection: vi.fn() }));
vi.mock("./useExploreSection", () => ({ useExploreSection: vi.fn() }));

const summary = () => fixture<SummaryResponse>("summary_family");
const retry = vi.fn();
const navigate = vi.fn();

beforeEach(() => {
  vi.restoreAllMocks();
  retry.mockClear();
  navigate.mockClear();
  vi.spyOn(navigation, "useAppNavigate").mockReturnValue(navigate);
  vi.mocked(useHomeSection).mockReset().mockReturnValue({ status: "data", data: summary(), error: null, retry });
  vi.mocked(useExploreSection).mockReset().mockReturnValue({ status: "ready", data: home, error: null, reason: null, retry });
  vi.spyOn(homeApi, "getHomeSummary").mockResolvedValue(summary());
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
  vi.mocked(useHomeSection).mockReturnValue({ status: "data", data: fixture<SummaryResponse>("summary_empty"), error: null, retry });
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

it("reads the scoped stored Home summary through the existing hook", async () => {
  renderPage();
  expect(useHomeSection).toHaveBeenCalled();
  const [load, deps] = vi.mocked(useHomeSection).mock.calls[0];
  const signal = new AbortController().signal;
  await load(signal);
  expect(homeApi.getHomeSummary).toHaveBeenCalledWith({ viewMode: "aggregate", memberId: null }, signal);
  expect(deps).toContain("aggregate");
  expect(useExploreSection).toHaveBeenCalledWith("/explore/home");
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
  vi.mocked(useHomeSection).mockReturnValue({ status: "loading", data: null, error: null, retry });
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
  vi.mocked(useHomeSection).mockReturnValue({ status: "error", data: null, error: new Error("summary unavailable"), retry });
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
  vi.mocked(useHomeSection).mockReturnValue({ status: "data", data: fixture<SummaryResponse>("summary_empty"), error: null, retry });
  const openImport = vi.fn();
  renderPage(openImport);
  fireEvent.click(screen.getByRole("button", { name: new RegExp(exploreHomeCopy.unlock) }));
  expect(openImport).toHaveBeenCalledExactlyOnceWith();
});

it("contains no score rank or report card text in either portfolio state", () => {
  const rendered = renderPage();
  expect(screen.getByTestId("ex-home-page")).not.toHaveTextContent(/\b(?:scores?|ranks?)\b|report[ -]?card/i);
  rendered.unmount();
  vi.mocked(useHomeSection).mockReturnValue({ status: "data", data: fixture<SummaryResponse>("summary_empty"), error: null, retry });
  renderPage();
  expect(screen.getByTestId("ex-home-page")).not.toHaveTextContent(/\b(?:scores?|ranks?)\b|report[ -]?card/i);
});
