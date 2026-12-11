import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as fx from "./fixtures";
import * as fc from "./fixtures/mfC";
import { buildRegistry } from "../../shell/registry/buildRegistry";
import { renderInShell } from "../../shell/testing";
import { fxByFund } from "./holdings/fixtures/byFundFixtures";

import { familyView } from "./fixtures/synopsis";
import type { SynopsisResponse } from "./types";

const synopsisResponse: SynopsisResponse = {
  scope: "aggregate", member_id: null, nav_as_of: "2026-11-25", partial: false, missing_funds: [],
  computed_at: "2026-11-30T09:12:00+05:30", members: null,
  insights: { largest_holding: null, spread: { fund_count: 9, amc_count: 6 },
    plan_split: familyView.data.plan_split, largest_amc: null, sips: familyView.data.sips },
  synopsis: familyView.data, empty: false, empty_reason: null, total_value: "4862310",
};

const mocks = vi.hoisted(() => ({
  getPortfolioSynopsis: vi.fn(),
  getAnalyticsScope: vi.fn(), retryAnalyticsScope: vi.fn(), getHoldingsBundle: vi.fn(), getAllocation: vi.fn(), getSips: vi.fn(),
  getSipsMonthly: vi.fn(), getCoverageGaps: vi.fn(), getHistoryPoints: vi.fn(), getMonthDetail: vi.fn(), getFundXray: vi.fn(),
  // The Overview now loads its wealth graph (D-7); this route test is about the page, so an empty graph is enough.
  getWealthBenchmarks: vi.fn(), getWealthSeries: vi.fn(),
}));
vi.mock("../auth/session", () => ({ getToken: () => "t1" }));
vi.mock("./api", () => mocks);
vi.mock("../auth/AuthContext", () => ({ useAuth: () => ({ me: null }), useOptionalAuth: () => ({ me: null }) }));
vi.mock("../analytics/AnalyticsView", () => ({ AnalyticsView: () => <h1>Analytics screen</h1> }));
vi.mock("../history/HistoryView", () => ({ HistoryView: () => <h1>History screen</h1> }));
vi.mock("../dashboard/DashboardView", () => ({ DashboardView: () => <h1>Dashboard screen</h1> }));

import { analyticsStore } from "./data/analyticsStore";

const members = [{ id: "m1", name: "Siddharth" }, { id: "m2", name: "Aarohi" }];
const mount = (path: string) => renderInShell(undefined, { path, scope: { members } });

beforeEach(() => {
  Object.values(mocks).forEach(m => m.mockReset());
  analyticsStore.invalidate();
  mocks.getPortfolioSynopsis.mockResolvedValue(structuredClone(synopsisResponse));
  const holdings = fx.aggregateHoldings();
  mocks.getHoldingsBundle.mockResolvedValue({ holdings: holdings.holdings, members: holdings.members, xirr: { lifetime: "0.1612", current: "0.1480", disclaimers: { lifetime: null, current: null } }, realized: holdings.realized_summary });
  mocks.getAllocation.mockResolvedValue(fx.allocation().allocation);
  mocks.getSips.mockResolvedValue(fx.sips().sips);
  mocks.getSipsMonthly.mockResolvedValue([]);
  mocks.getCoverageGaps.mockResolvedValue([]);
  mocks.getHistoryPoints.mockResolvedValue([]);
  mocks.getAnalyticsScope.mockResolvedValue(fc.analyticsMfC());
  mocks.getFundXray.mockResolvedValue(fxByFund);
  mocks.getWealthBenchmarks.mockResolvedValue({ options: [], recommended_index: "" });
  mocks.getWealthSeries.mockResolvedValue({ empty: true, points: [], benchmark: null });
});

describe("Mutual Funds routes", () => {
  it("renders the new Overview at /portfolio/mutual-funds, not the old Dashboard or its temporary tab strip", async () => {
    mount("/portfolio/mutual-funds");
    expect(await screen.findByRole("heading", { level: 1, name: "All Investments" }, { timeout: 4000 })).toBeInTheDocument();
    await screen.findByTestId("value-total", {}, { timeout: 4000 });
    expect(screen.queryByRole("heading", { name: "Dashboard screen" })).not.toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Mutual Fund pages" })).not.toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Mutual Funds sections" })).toBeInTheDocument();
  });
  it("renders the Performance page at its own path, with the benchmark block built", async () => {
    mount("/portfolio/mutual-funds/performance");
    expect(await screen.findByRole("heading", { level: 1, name: "Performance" })).toBeInTheDocument();
    const block = await screen.findByTestId("block-benchmark");
    expect(block).toHaveTextContent("Benchmark Comparison (XIRR)");
    expect(block).not.toHaveTextContent("Coming soon");
    expect(screen.getByRole("tab", { name: "Per-Fund vs Benchmark" })).toBeInTheDocument();
  });
  it.each([
    ["/portfolio/mutual-funds/allocation", "Allocation", "allocation-cards"],
    ["/portfolio/mutual-funds/holdings", "Holdings", "mf-hold-byfund-table"],
    ["/portfolio/mutual-funds/transactions", "Transactions", "transactions-cards"],
    ["/portfolio/mutual-funds/overlap", "Overlap", "overlap-cards"],
    ["/portfolio/mutual-funds/analytics", "Other Analytics", "analytics-groups"],
  ])("renders %s as a real page inside the frame", async (path, title, testId) => {
    mount(path);
    expect(await screen.findByRole("heading", { level: 1, name: title })).toBeInTheDocument();
    expect(await screen.findByTestId(testId)).toBeInTheDocument();
    if (title === "Holdings") {
      expect(screen.getByTestId("mf-hold-switch-by-fund")).toHaveAttribute("aria-pressed", "true");
      expect(screen.queryByTestId("card-all-stocks")).not.toBeInTheDocument();
      expect(screen.queryByRole("combobox", { name: "Search stocks" })).not.toBeInTheDocument();
    }
    expect(screen.queryByText("Coming soon")).not.toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Mutual Funds sections" })).toBeInTheDocument();
  });
  it("renders the Overlap and Other Analytics pages from one analytics request each and no old screen", async () => {
    mount("/portfolio/mutual-funds/overlap");
    await screen.findByTestId("overlap-cards");
    expect(mocks.getAnalyticsScope).toHaveBeenCalledTimes(1);
    expect(mocks.getHoldingsBundle).not.toHaveBeenCalled();
    expect(screen.queryByRole("heading", { name: "Analytics screen" })).not.toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Mutual Fund pages" })).not.toBeInTheDocument();
  });
  it("renders Other Analytics without the old Analytics screen or its temporary strip", async () => {
    mount("/portfolio/mutual-funds/analytics");
    await screen.findByTestId("analytics-groups");
    expect(screen.queryByRole("heading", { name: "Analytics screen" })).not.toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Mutual Fund pages" })).not.toBeInTheDocument();
    expect(mocks.getAnalyticsScope).toHaveBeenCalledTimes(1);
  });
  it("leaves /history on the old screen with its temporary strip until its own run", async () => {
    mount("/portfolio/mutual-funds/history");
    expect(await screen.findByRole("heading", { name: "History screen" })).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Mutual Fund pages" })).toBeInTheDocument();
  });
  it("has all eight Mutual Funds routes live (the History route still shows the old screen)", () => {
    const status = Object.fromEntries(buildRegistry().filter(route => route.id.startsWith("portfolio-mutual-funds")).map(route => [route.id, route.status]));
    expect(status).toMatchObject({
      "portfolio-mutual-funds": "live", "portfolio-mutual-funds-analytics": "live", "portfolio-mutual-funds-history": "live",
      "portfolio-mutual-funds-performance": "live", "portfolio-mutual-funds-allocation": "live", "portfolio-mutual-funds-holdings": "live",
      "portfolio-mutual-funds-transactions": "live", "portfolio-mutual-funds-overlap": "live",
    });
  });
});
