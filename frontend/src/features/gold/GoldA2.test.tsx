import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import contractDData from "@/test/fixtures/qa-fixes/contract-d-gold-stamp.json";
import type { ContractDGoldStamp } from "@/types/qaFixes";
import { GoldBenchmarkCard } from "./GoldBenchmarkCard";
import { GoldHoldingsTable } from "./GoldHoldingsTable";
import { SameMoneyInGoldCard } from "./SameMoneyInGoldCard";
import type { GoldHolding, GoldTilesData } from "./goldDashboard.types";

const contractD = contractDData as ContractDGoldStamp;

const baseTiles: GoldTilesData = {
  total_value: "478400",
  invested: "420000",
  profit_loss: "58400",
  xirr: "12.4",
  gold_quantity: "60",
  sgb_interest_received: "2500",
  share_of_tracked_wealth: "1.7",
  next_sgb_maturity: null,
  excluded_count: 0,
  excluded_value: null,
};

function makeHoldings(): GoldHolding[] {
  return contractD.holdings.map((h) => ({
    id: String(h.id),
    name: h.name,
    gold_type: h.id === 1 ? "physical" : "sgb",
    owners: [{ member_id: "m1", name: "Asha", share_pct: "100" }],
    quantity: "25",
    fine_grams: "22.9",
    invested: "180000",
    value: "210000",
    gain: "30000",
    return_pct: "16.7",
    xirr: null,
    status: "ok",
    as_of: "2026-11-01",
    source: "manual",
    cost_basis_kind: "purchased",
    entry_precision: "exact",
    invested_label: "Invested",
    return_label: null,
    chip: null,
    making_charge_pct: h.making_charge_pct,
    xirr_hint: h.xirr_hint,
  }));
}

describe("Gold A2-3", () => {
  it("sentence_reads_down_when_direction_down", () => {
    render(
      <SameMoneyInGoldCard
        data={null}
        familyXirr={null}
        thisMonth={{
          gain: String(contractD.same_money.amount_rupees),
          rate_change_pct: String(contractD.same_money.rate_change_pct),
          direction: contractD.same_money.direction,
          rate_direction: contractD.same_money.rate_direction,
          history_since: contractD.same_money.history_since,
          one_year_pct: contractD.same_money.one_year_pct,
        }}
      />
    );
    const sentence = screen.getByTestId("gd-benchmark-this-month");
    expect(sentence.textContent).toContain("Your gold is down");
    expect(sentence.textContent).toContain("₹1,981");
    expect(sentence.textContent).toContain("The gold rate fell");
    expect(sentence.textContent).not.toContain("up -₹");
  });

  it("one_year_hidden_when_null_and_since_date_shown", () => {
    render(
      <>
        <GoldBenchmarkCard returns={{ "3Y": "14.20" }} />
        <SameMoneyInGoldCard
          data={null}
          familyXirr={null}
          thisMonth={{
            gain: String(contractD.same_money.amount_rupees),
            rate_change_pct: String(contractD.same_money.rate_change_pct),
            direction: contractD.same_money.direction,
            rate_direction: contractD.same_money.rate_direction,
            history_since: contractD.same_money.history_since,
            one_year_pct: contractD.same_money.one_year_pct,
          }}
        />
      </>
    );
    expect(screen.queryByTestId("gd-benchmark-1Y")).not.toBeInTheDocument();
    expect(screen.getByTestId("gd-benchmark-this-month")).toHaveTextContent("since 11 May 2026");
  });

  it("estimated_row_shows_making_charge_pct", () => {
    render(
      <GoldHoldingsTable
        holdings={makeHoldings()}
        tiles={baseTiles}
        showFamilyTotal={false}
        onOpenHolding={vi.fn()}
      />
    );
    const firstRow = screen.getAllByTestId("gd-dashboard-holding")[0];
    expect(within(firstRow).getByText(/8\.0% making charge/)).toBeInTheDocument();
  });

  it("xirr_dash_shows_needs_year_hint", () => {
    render(
      <GoldHoldingsTable
        holdings={makeHoldings()}
        tiles={baseTiles}
        showFamilyTotal={false}
        onOpenHolding={vi.fn()}
      />
    );
    const firstRow = screen.getAllByTestId("gd-dashboard-holding")[0];
    expect(within(firstRow).getByText("XIRR needs a year of history")).toBeInTheDocument();
  });
});
