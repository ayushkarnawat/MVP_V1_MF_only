import { screen, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { getFundScore } from "@/features/explore/api";
import type { FundScore } from "@/features/explore/types";
import { renderInShell } from "@/shell/testing";
import { OverviewPage } from "./OverviewPage";
import { fixture, IDS } from "./fixtures";
import { debtFunds } from "./fixtures/debtFund";
import readyScore from "./overview/fixtures/score_ready_with_diagnostics.json";
import type { CompositionResponse } from "./types";

vi.mock("@/components/ui/charts", () => ({
  LineAreaChart: () => <div data-testid="line-chart" />,
  PieChart: ({ children }: { children?: ReactNode }) => <div>{children}</div>,
  PieSlice: () => null,
  GroupedBarChart: () => <div />,
}));
const api = vi.hoisted(() => ({
  summary: vi.fn(), performance: vi.fn(), returns: vi.fn(), score: vi.fn(),
  categorySeries: vi.fn(), categoryReturns: vi.fn(), risk: vi.fn(), composition: vi.fn(), holdings: vi.fn(),
}));
vi.mock("./api", () => ({ fundPageApi: api }));
vi.mock("@/features/explore/api", () => ({ getFundScore: vi.fn() }));

beforeEach(() => {
  vi.clearAllMocks();
  api.summary.mockResolvedValue(fixture("summary_family"));
  api.performance.mockResolvedValue(fixture("performance_1y_equity"));
  api.returns.mockResolvedValue(fixture("returns_inception"));
  api.score.mockResolvedValue(fixture("score_stored"));
  vi.mocked(getFundScore).mockResolvedValue(readyScore as FundScore);
  api.categorySeries.mockResolvedValue(fixture("peers_series_1y"));
  api.categoryReturns.mockResolvedValue(fixture("peers_returns"));
  api.risk.mockResolvedValue(fixture("risk_equity"));
  api.holdings.mockResolvedValue(fixture("holdings_all"));
});

function mount(schemeId: string) {
  return renderInShell(<OverviewPage schemeId={schemeId} />, { path: `/portfolio/mutual-funds/funds/${schemeId}` });
}

describe("OverviewPage debt contract", () => {
  it("chooses debt cards by kind", async () => {
    const fund = debtFunds.corporate;
    api.summary.mockResolvedValue(fund.summary);
    api.composition.mockResolvedValue(fund.composition);
    api.score.mockResolvedValue({ status: "unavailable", reason: "diversified_equity_only" });
    vi.mocked(getFundScore).mockResolvedValue({ status: "unavailable", reason: "score_off" });
    const debt = mount(fund.summary.scheme.id);
    expect(await screen.findByTestId("debt-fund-profile-band")).toBeInTheDocument();
    expect(await screen.findByTestId("debt-fund-credit-bar")).toBeInTheDocument();
    expect(screen.getAllByTestId("debt-fund-ladder-row")).toHaveLength(6);
    expect(screen.getByTestId("debt-fund-bond-table")).toBeInTheDocument();
    expect(screen.getByTestId("debt-fund-not-scored")).toHaveTextContent("Not scored yet.");
    expect(screen.queryByTestId("ex-score-value")).toBeNull();
    expect(screen.queryByTestId("fund-score-section")).toBeNull();
    const band = screen.getByRole("region", { name: "Fund summary" });
    expect(within(band).getByText("YTM")).toBeInTheDocument();
    expect(band).toHaveTextContent("7.38%");
    expect(within(band).getByText("Mod. duration")).toBeInTheDocument();
    expect(band).toHaveTextContent("3.10 yrs");
    debt.unmount();
  });

  it.each([false, true])("leaves an equity fund unchanged (explicit kind: %s)", async explicitKind => {
      const composition = fixture<CompositionResponse>("composition");
      if (explicitKind) composition.kind = "equity";
      api.composition.mockResolvedValue(composition);
      const equity = mount(IDS.scheme);
      expect(await screen.findByRole("heading", { level: 1, name: "Alpha Flexi Cap Fund - Direct Plan" })).toBeInTheDocument();
      expect(await screen.findByTestId("ex-score-value")).toHaveTextContent("77.7");
      expect(await screen.findByTestId("tile-value-figure")).toHaveTextContent("\u20b92,250");
      expect(await screen.findByTestId("cell-fund-1Y")).toHaveTextContent("10.0%");
      expect(screen.getByTestId("line-chart")).toBeInTheDocument();
      expect(await screen.findByRole("heading", { name: "Top 10 Holdings (12 stocks)" })).toBeInTheDocument();
      expect(screen.getByTestId("top-row-1")).toHaveTextContent("Golden Stock 4");
      for (const label of ["Market Cap", "Sector", "Asset Type"]) expect(screen.getByRole("button", { name: label })).toBeInTheDocument();
      for (const id of ["debt-fund-profile-band", "debt-fund-credit-bar", "debt-fund-ladder-row", "debt-fund-bond-table", "debt-fund-not-scored", "debt-fund-late-banner"]) expect(screen.queryByTestId(id)).toBeNull();
      equity.unmount();
  });
});
