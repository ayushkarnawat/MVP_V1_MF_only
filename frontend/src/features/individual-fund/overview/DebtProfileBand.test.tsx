import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { debtFunds } from "../fixtures/debtFund";
import { DebtProfileBand } from "./DebtProfileBand";

describe("DebtProfileBand", () => {
  it("shows six cells with values and a basis chip per metric", () => {
    render(<DebtProfileBand composition={debtFunds.corporate.composition} />);
    const band = screen.getByTestId("debt-fund-profile-band");
    expect(within(band).getByText("Debt profile")).toBeInTheDocument();
    const cells = within(band).getAllByTestId("debt-fund-profile-cell");
    expect(cells).toHaveLength(6);
    const expected = [
      ["Portfolio YTM", "7.38%"], ["Mod. duration", "3.10 yrs"],
      ["Macaulay duration", "3.31 yrs"], ["Avg maturity", "4.20 yrs"],
      ["Risk class (PRC)", "B-III"], ["Riskometer", "Moderate"],
    ];
    expected.forEach(([label, value], index) => {
      expect(cells[index]).toHaveTextContent(label);
      expect(cells[index]).toHaveTextContent(value);
      expect(within(cells[index]).getByTestId("debt-fund-basis-chip")).toHaveTextContent("31 Oct 2026");
    });
    expect(band).toHaveTextContent("PRC B-III: moderate interest-rate risk, relatively high credit risk allowed by the scheme rules (the limit, not what it holds now).");
  });

  it("unknown cell shows its reason sentence", () => {
    render(<DebtProfileBand composition={debtFunds.partial.composition} />);
    const cell = screen.getAllByTestId("debt-fund-profile-cell").find(row => within(row).queryByText("Risk class (PRC)"));
    expect(cell).toBeDefined();
    expect(cell).toHaveTextContent("Unknown");
    expect(cell).toHaveTextContent("Alpha's files do not print the risk-class cell.");
    expect(screen.getAllByTestId("debt-fund-basis-chip").some(chip => chip.textContent?.includes("Computed"))).toBe(true);
    expect(screen.getAllByTestId("debt-fund-basis-chip").some(chip => chip.textContent?.includes("Factsheet"))).toBe(true);
  });

  it("does not throw when basis or as_of is absent", () => {
    const composition = structuredClone(debtFunds.corporate.composition);
    const dp = composition.debt_profile as unknown as Record<string, unknown>;
    delete dp.basis;
    delete dp.as_of;
    render(<DebtProfileBand composition={composition} />);
    expect(screen.getAllByTestId("debt-fund-profile-cell")).toHaveLength(6);
  });
});
