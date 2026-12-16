import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import contractBData from "@/test/fixtures/qa-fixes/contract-b-wealth.json";
import type { ContractBWealth } from "@/types/qaFixes";
import { FamilyCards } from "../home/components/FamilyCards";
import { Allocation } from "../home/sections/Allocation";
import type { AllocationResponse } from "../home/types";
import allocationFamily from "../home/fixtures/allocation_family.json";
import family from "./fixtures/re_dashboard_family.json";
import { RealEstateDashboardPage } from "./RealEstateDashboardPage";
import { RealEstateTiles } from "./RealEstateTiles";

const contractWealth = contractBData as ContractBWealth;

describe("Real Estate and zero member A2-4", () => {
  it("tiles_show_values_not_dashes", () => {
    render(
      <RealEstateTiles
        tiles={{
          ...family.tiles,
          share_of_wealth_pct: "62.2",
          oldest_valuation: "2024-03-15",
        }}
      />
    );
    const tiles = screen.getAllByTestId("re-dashboard-tile");
    expect(within(tiles[6]).getByTestId("re-dashboard-tile-value")).toHaveTextContent("62.2%");
    expect(within(tiles[7]).getByTestId("re-dashboard-tile-value")).toHaveTextContent("15 Mar 2024");
  });

  it("empty_chart_cards_are_hidden", () => {
    render(
      <RealEstateDashboardPage
        data={family}
        growth={null}
        onAddProperty={vi.fn()}
        onOpenProperty={vi.fn()}
      />
    );
    expect(screen.queryByTestId("re-dashboard-allocation")).not.toBeInTheDocument();
    expect(screen.queryByTestId("re-dashboard-rented-yield")).not.toBeInTheDocument();
    expect(screen.queryByTestId("re-dashboard-gross-net")).not.toBeInTheDocument();
    expect(screen.queryByTestId("re-dashboard-growth")).not.toBeInTheDocument();
  });

  it("zero_value_member_row_hidden", () => {
    render(
      <FamilyCards
        members={[
          { id: "m1", name: "Asha Rao", value: "2200.00", percentage: "100.0" },
          { id: "m2", name: "Zero Member", value: "0.00", percentage: "0.0" },
        ]}
        onSelectMember={vi.fn()}
      />
    );
    expect(screen.getByTestId("family-row-m1")).toBeInTheDocument();
    expect(screen.queryByTestId("family-row-m2")).not.toBeInTheDocument();
  });

  it("coming_soon_placeholders_hidden", () => {
    render(
      <Allocation
        status="data"
        data={allocationFamily as AllocationResponse}
        scope="aggregate"
        memberName={null}
        onSelectMember={vi.fn()}
        onRetry={vi.fn()}
        contractWealth={contractWealth}
      />
    );
    expect(screen.queryByTestId(/^legend-soon-/)).not.toBeInTheDocument();
  });
});
