import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import contractBData from "@/test/fixtures/qa-fixes/contract-b-wealth.json";
import type { ContractBWealth } from "@/types/qaFixes";
import { fixture } from "./fixtures";
import { ShareOfWealth } from "./ShareOfWealth";
import { Allocation } from "./sections/Allocation";
import { WealthCard } from "./sections/WealthCard";
import type { AllocationResponse, BenchmarksResponse, HomePeriod, WealthSeriesResponse } from "./types";

vi.mock("@/components/ui/charts", () => ({
  LineAreaChart: () => <div data-testid="line-chart" />,
}));

const contractWealth = contractBData as ContractBWealth;

function renderWealthCard(period: HomePeriod = "1M") {
  return render(
    <WealthCard
      status="data"
      data={fixture<WealthSeriesResponse>("wealth_1m_family_benchmark")}
      scope="aggregate"
      memberName={null}
      period={period}
      onPeriodChange={vi.fn()}
      customRange={{ from: null, to: null }}
      onCustomRangeChange={vi.fn()}
      today="2026-10-23"
      benchmarkOptions={fixture<BenchmarksResponse>("benchmarks_family").options}
      benchmarks={["nifty_50"]}
      onBenchmarksChange={vi.fn()}
      hidden={false}
      onToggleHidden={vi.fn()}
      onRetry={vi.fn()}
      onImport={vi.fn()}
      contractWealth={contractWealth}
    />
  );
}

describe("Home wealth A2-2", () => {
  it("headline_shows_total_rupees_whole", () => {
    renderWealthCard();
    expect(screen.getByTestId("wealth-total")).toHaveTextContent("₹2,89,59,272");
  });

  it("class_bar_rows_match_contract_values_and_shares", () => {
    render(<ShareOfWealth data={null} contractWealth={contractWealth} />);
    const mfRow = screen.getByTestId("qf-home-class-row-mutual_funds");
    expect(within(mfRow).getByText(/₹1,04,80,872/)).toBeInTheDocument();
    expect(within(mfRow).getByText("36.2%")).toBeInTheDocument();

    const goldRow = screen.getByTestId("qf-home-class-row-gold");
    expect(within(goldRow).getByText(/₹4,78,400/)).toBeInTheDocument();
    expect(within(goldRow).getByText("1.7%")).toBeInTheDocument();

    const reRow = screen.getByTestId("qf-home-class-row-real_estate_net");
    expect(within(reRow).getByText(/₹1,80,00,000/)).toBeInTheDocument();
    expect(within(reRow).getByText("62.2%")).toBeInTheDocument();
  });

  it("donut_total_equals_headline", () => {
    renderWealthCard();
    const headlineTotal = screen.getByTestId("wealth-total").textContent;
    render(
      <Allocation
        status="data"
        data={fixture<AllocationResponse>("allocation_family")}
        scope="aggregate"
        memberName={null}
        onSelectMember={vi.fn()}
        onRetry={vi.fn()}
        contractWealth={contractWealth}
      />
    );
    expect(screen.getByTestId("donut-center-value").textContent).toBe(headlineTotal);
  });

  it("rows_link_to_gold_and_real_estate", () => {
    render(<ShareOfWealth data={null} contractWealth={contractWealth} />);
    expect(screen.getByTestId("qf-home-class-row-gold")).toHaveAttribute("href", "/portfolio/gold");
    expect(screen.getByTestId("qf-home-class-row-real_estate_net")).toHaveAttribute("href", "/portfolio/real-estate");
  });

  it("untracked_line_lists_only_untracked", () => {
    render(<ShareOfWealth data={null} contractWealth={contractWealth} />);
    expect(screen.getByTestId("qf-home-untracked-line")).toHaveTextContent(
      "Direct stocks, FDs and bonds, US stocks: coming soon"
    );
  });

  it("market_change_label_says_market_priced_assets", () => {
    renderWealthCard();
    expect(screen.getByTestId("qf-home-market-change-label")).toHaveTextContent(
      "(market-priced assets only)"
    );
  });

  it("wealth_badge_uses_contract_change_for_1d", () => {
    renderWealthCard("1D");
    const badge = screen.getByTestId("change-badge");
    expect(badge).toHaveTextContent("₹71,200");
    expect(badge).toHaveTextContent("+0.70%");
  });

  it("wealth_badge_uses_period_change_for_1m", () => {
    renderWealthCard("1M");
    const badge = screen.getByTestId("change-badge");
    expect(badge).toHaveTextContent("₹116");
    expect(badge).toHaveTextContent("+2.28%");
  });

  it("wealth_badge_label_follows_period", () => {
    const { rerender } = renderWealthCard("1D");
    expect(screen.getByTestId("qf-home-market-change-label")).toHaveTextContent("Portfolio change today");
    rerender(
      <WealthCard
        status="data"
        data={fixture<WealthSeriesResponse>("wealth_1m_family_benchmark")}
        scope="aggregate"
        memberName={null}
        period="1Y"
        onPeriodChange={vi.fn()}
        customRange={{ from: null, to: null }}
        onCustomRangeChange={vi.fn()}
        today="2026-10-23"
        benchmarkOptions={fixture<BenchmarksResponse>("benchmarks_family").options}
        benchmarks={["nifty_50"]}
        onBenchmarksChange={vi.fn()}
        hidden={false}
        onToggleHidden={vi.fn()}
        onRetry={vi.fn()}
        onImport={vi.fn()}
        contractWealth={contractWealth}
      />
    );
    expect(screen.getByTestId("qf-home-market-change-label")).toHaveTextContent("Portfolio change this year");
  });
});
