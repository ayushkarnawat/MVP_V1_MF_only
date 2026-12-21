import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import fundScoresReady from "@/features/fund-scores/fixtures/fund_scores.json";
import fundScoresHidden from "@/features/fund-scores/fixtures/fund_scores_hidden.json";
import type { FundScoresPayload, FundScoresUnavailable } from "@/features/fund-scores/types";
import { indexVisible, sectionsForTab, type MfTabId } from "../../../lib/pageSections";
import { renderInShell } from "../../../shell/testing";
import * as fx from "../fixtures";
import * as fb from "../fixtures/mfB";
import * as fc from "../fixtures/mfC";
import type { HistoryPoint } from "../types";
import { fxByFund } from "../holdings/fixtures/byFundFixtures";

import { familyView } from "../fixtures/synopsis";
import type { SynopsisResponse } from "../types";

const synopsisResponse: SynopsisResponse = {
  scope: "aggregate", member_id: null, nav_as_of: "2026-11-25", partial: false, missing_funds: [],
  computed_at: "2026-11-30T09:12:00+05:30", members: null,
  insights: { largest_holding: null, spread: { fund_count: 9, amc_count: 6 },
    plan_split: familyView.data.plan_split, largest_amc: null, sips: familyView.data.sips },
  synopsis: familyView.data, empty: false, empty_reason: null, total_value: "4862310",
};

const mocks = vi.hoisted(() => ({
  getPortfolioSynopsis: vi.fn(),
  getAnalyticsScope: vi.fn(),
  retryAnalyticsScope: vi.fn(),
  getHoldingsBundle: vi.fn(),
  getAllocation: vi.fn(),
  getSips: vi.fn(),
  getSipsMonthly: vi.fn(),
  getCoverageGaps: vi.fn(),
  getHistoryPoints: vi.fn(),
  getMonthDetail: vi.fn(),
  getFundXray: vi.fn(),
  getWealthBenchmarks: vi.fn(),
  getWealthSeries: vi.fn(),
  fetchFundScores: vi.fn(),
}));

vi.mock("../../auth/session", () => ({ getToken: () => "t1" }));
vi.mock("../../auth/AuthContext", () => ({ useAuth: () => ({ me: { user_id: "u-1" } }), useOptionalAuth: () => ({ me: { user_id: "u-1" } }) }));
vi.mock("../api", () => mocks);
vi.mock("@/features/fund-scores/api", () => ({ fetchFundScores: mocks.fetchFundScores }));
vi.mock("../../import/api", () => ({ postOpeningBalance: vi.fn().mockResolvedValue({}) }));
vi.mock("../../dashboard/api", () => ({
  getAggregateDistributorComparison: vi.fn().mockResolvedValue({ members: [], rows: [] }),
  getMemberDistributorComparison: vi.fn().mockResolvedValue([]),
  getFundNavHistory: vi.fn().mockResolvedValue({
    scheme_id: "S-KOTAK",
    period: "1Y",
    requested_period: "1Y",
    clamped: false,
    points: [],
    overall_return_pct: null,
  }),
}));

import { analyticsStore } from "../data/analyticsStore";
import AllocationPage from "../allocation/AllocationPage";
import HoldingsPage from "../holdings/HoldingsPage";
import OtherAnalyticsPage from "../other/OtherAnalyticsPage";
import OverlapPage from "../overlap/OverlapPage";
import OverviewPage from "../overview/OverviewPage";
import PerformancePage from "../performance/PerformancePage";
import TransactionsPage from "../transactions/TransactionsPage";

const members = [
  { id: "m1", name: "Siddharth" },
  { id: "m2", name: "Aarohi" },
  { id: "m3", name: "Parents" },
];

const FIVE_HISTORY: HistoryPoint[] = [
  ["2026-06-30", "1800000.00"],
  ["2026-07-31", "1860000.00"],
  ["2026-08-31", "1920000.00"],
  ["2026-09-30", "1990000.00"],
  ["2026-10-31", "2060000.00"],
].map(([month, text]) => ({
  month,
  value: Number(text),
  invested: 1500000,
  valueText: text,
  investedText: "1500000.00",
  partial: false,
  missing: [],
}));

// Conditional sections across tabs:
// - Overview: member mode hides Family Members; holdings-not-ready hides Value over time;
//   SoldFundsSection and SummaryStrip are not indexed.
// - Overlap: fewer than two funds (or category card grid) hides all 4 cards (0 sections).
// - Other Analytics: unavailable fund scores hides analytics-scores (3 visible groups).
// - Holdings Across: the X-Ray print entry belongs to a separate view, not this screen.
const TAB_CASES: Array<{
  tab: MfTabId;
  path: string;
  render: () => ReturnType<typeof renderInShell>;
  waitForReady: () => Promise<unknown>;
  useCombinedAnalytics?: boolean;
  screenSectionIds?: string[];
  absentSectionIds?: string[];
}> = [
  {
    tab: "overview",
    path: "/portfolio/mutual-funds",
    render: () => renderInShell(<OverviewPage />, { path: "/portfolio/mutual-funds", scope: { members } }),
    waitForReady: async () => {
      await screen.findByTestId("value-total");
      await screen.findByRole("heading", { name: "AMC Allocation" });
      await screen.findByRole("heading", { name: "Quick Insights" });
    },
    useCombinedAnalytics: true,
  },
  {
    tab: "performance",
    path: "/portfolio/mutual-funds/performance",
    render: () => renderInShell(<PerformancePage />, { path: "/portfolio/mutual-funds/performance", scope: { members } }),
    waitForReady: async () => {
      await screen.findByTestId("xirr-value");
      await screen.findByTestId("point-2026-10-31");
      await screen.findByTestId("block-benchmark");
    },
    useCombinedAnalytics: true,
  },
  {
    tab: "allocation",
    path: "/portfolio/mutual-funds/allocation",
    render: () => renderInShell(<AllocationPage />, { path: "/portfolio/mutual-funds/allocation", scope: { members } }),
    waitForReady: () => screen.findByTestId("manager-row-harsha-upadhyaya-kotak-mahindra-mf"),
  },
  {
    tab: "holdings",
    path: "/portfolio/mutual-funds/holdings?view=across",
    render: () => renderInShell(<HoldingsPage />, { path: "/portfolio/mutual-funds/holdings?view=across", scope: { members } }),
    waitForReady: () => screen.findByRole("table", { name: "All stock holdings" }),
    screenSectionIds: ["holdings-top-by-fund", "holdings-all-stocks"],
    absentSectionIds: ["holdings-xray"],
  },
  {
    tab: "transactions",
    path: "/portfolio/mutual-funds/transactions",
    render: () => renderInShell(<TransactionsPage />, { path: "/portfolio/mutual-funds/transactions", scope: { members } }),
    waitForReady: () => screen.findByTestId("tile-invested-value"),
  },
  {
    tab: "overlap",
    path: "/portfolio/mutual-funds/overlap",
    render: () => renderInShell(<OverlapPage />, { path: "/portfolio/mutual-funds/overlap", scope: { members } }),
    waitForReady: () => screen.findByTestId("stat-strip"),
    useCombinedAnalytics: true,
  },
  {
    tab: "analytics",
    path: "/portfolio/mutual-funds/analytics",
    render: () => renderInShell(<OtherAnalyticsPage />, { path: "/portfolio/mutual-funds/analytics", scope: { members } }),
    waitForReady: async () => {
      await screen.findByTestId("group-ranking");
      await screen.findByTestId("fund-scores-group");
    },
    useCombinedAnalytics: true,
    screenSectionIds: ["analytics-cost", "analytics-scores", "analytics-category", "analytics-ranking"],
    absentSectionIds: [],
  },
];

beforeEach(() => {
  Object.values(mocks).forEach(m => m.mockReset());
  analyticsStore.invalidate();
  mocks.getPortfolioSynopsis.mockResolvedValue(structuredClone(synopsisResponse));

  const agg = fx.aggregateHoldings();
  mocks.getHoldingsBundle.mockResolvedValue({
    holdings: fx.holdings(),
    members: agg.members,
    xirr: {
      lifetime: "0.1612",
      current: "0.1480",
      disclaimers: {
        lifetime: { alt_xirr: "0.1105", opening_cost_share: "0.3800" },
        current: null,
      },
    },
    realized: agg.realized_summary!,
  });
  mocks.getAllocation.mockResolvedValue(fx.allocation().allocation);
  mocks.getSips.mockResolvedValue(fx.sips().sips);
  mocks.getSipsMonthly.mockResolvedValue([]);
  mocks.getCoverageGaps.mockResolvedValue([]);
  mocks.getHistoryPoints.mockResolvedValue(FIVE_HISTORY);
  mocks.getMonthDetail.mockResolvedValue(fx.monthDetail());
  mocks.getFundXray.mockResolvedValue(fxByFund);
  mocks.getWealthBenchmarks.mockResolvedValue({ options: [], recommended_index: null });
  mocks.getWealthSeries.mockResolvedValue({
    period: "1Y",
    from_date: "2025-11-23",
    to_date: "2026-11-23",
    points: [],
    benchmarks: {},
    partial: false,
    missing_funds: [],
  });
  mocks.retryAnalyticsScope.mockResolvedValue({ dispatched: true });
  mocks.fetchFundScores.mockResolvedValue(structuredClone(fundScoresReady) as FundScoresPayload);
});

describe("Mutual Funds section anchors guard", () => {
  it.each(TAB_CASES)(
    "$tab renders every screen section exactly once and leaves no unindexed SectionCard",
    async ({ tab, render, waitForReady, useCombinedAnalytics, screenSectionIds, absentSectionIds = [] }) => {
      mocks.getAnalyticsScope.mockResolvedValue(
        useCombinedAnalytics ? (tab === "overlap" || tab === "analytics" ? fc.analyticsMfC() : fx.analyticsCombined()) : fb.analyticsMfB()
      );

      const { container } = render();
      await waitForReady();

      const registered = sectionsForTab(tab);
      const expected = screenSectionIds ?? registered.map(section => section.id);
      expect(indexVisible(tab)).toBe(registered.length >= 3);
      expect([...expected, ...absentSectionIds].sort()).toEqual(registered.map(section => section.id).sort());
      for (const id of absentSectionIds) {
        expect(container.querySelectorAll(`[id="${id}"]`), `${id} should not render in this view`).toHaveLength(0);
      }

      for (const id of expected) {
        const matches = container.querySelectorAll(`[id="${id}"]`);
        expect(matches, `Expected exactly one element with id="${id}" on ${tab}`).toHaveLength(1);
      }

      const idSelector = expected.map(id => `[id="${id}"]`).join(", ");
      const labelledSections = [...container.querySelectorAll("section[aria-labelledby]")];
      for (const el of labelledSections) {
        const covered = idSelector ? el.closest(idSelector) !== null : false;
        const excluded = el.hasAttribute("data-section-excluded");
        expect(
          covered || excluded,
          `Found <section aria-labelledby> on ${tab} that is neither in sectionsForTab("${tab}") nor marked data-section-excluded`
        ).toBe(true);
      }
    }
  );

  it("analytics omits analytics-scores when fund scores are unavailable", async () => {
    mocks.getAnalyticsScope.mockResolvedValue(fc.analyticsMfC());
    mocks.fetchFundScores.mockResolvedValue(structuredClone(fundScoresHidden) as FundScoresUnavailable);

    const { container } = renderInShell(<OtherAnalyticsPage />, {
      path: "/portfolio/mutual-funds/analytics",
      scope: { members },
    });
    await screen.findByTestId("group-ranking");

    expect(container.querySelectorAll('[id="analytics-scores"]')).toHaveLength(0);
    for (const id of ["analytics-cost", "analytics-category", "analytics-ranking"]) {
      expect(container.querySelectorAll(`[id="${id}"]`)).toHaveLength(1);
    }
  });
});
