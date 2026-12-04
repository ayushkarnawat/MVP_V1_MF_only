import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { DEBT_SCENARIO_COPY } from "@/lib/debtScenarioCopy";
import { debtScenario, noApprovedDebtScenario, noDurationScenario } from "../planning/fixtures/debtScenario";
import { HypotheticalResultView } from "./HypotheticalResultView";

describe("debt hypothetical results", () => {
  it("shows the rate table with total and negative moves in the negative colour", () => {
    render(<HypotheticalResultView result={debtScenario()} />);
    const table = screen.getByTestId("debt-scenario-rate-table");
    for (const heading of DEBT_SCENARIO_COPY.headers) {
      expect(within(table).getByRole("columnheader", { name: heading })).toBeInTheDocument();
    }
    expect(screen.getByText(DEBT_SCENARIO_COPY.rateTitle)).toBeInTheDocument();
    expect(screen.getByText(DEBT_SCENARIO_COPY.rateExplanation)).toBeInTheDocument();
    const rows = within(table).getAllByTestId("debt-scenario-row");
    expect(rows).toHaveLength(7);
    expect(rows[0]).toHaveTextContent("Beacon Liquid Fund");
    expect(rows[1]).toHaveTextContent("Alpha Corporate Bond");
    const lossCells = within(rows[1]).getAllByRole("cell").filter(cell => /[−-]/.test(cell.textContent ?? ""));
    expect(lossCells).toHaveLength(2);
    for (const cell of lossCells) expect(cell).toHaveClass("text-[var(--neg-text)]");
    const total = within(table).getByTestId("debt-scenario-total");
    expect(total).toHaveTextContent("Your debt, total");
    expect(total).toHaveTextContent(/81,700/);
  });

  it("fund with no duration shows the assumption label", () => {
    render(<HypotheticalResultView result={noDurationScenario()} />);
    const row = screen.getAllByTestId("debt-scenario-row").find(element => element.textContent?.includes("Alpha Corporate Bond"));
    expect(row).toBeDefined();
    expect(row).toHaveTextContent("assumption, no duration");
    expect(row).not.toHaveTextContent("0.00 yrs");
  });

  it("credit card shows three rating rows with spreads from the response", () => {
    render(<HypotheticalResultView result={debtScenario()} />);
    expect(screen.getByText("If credit spreads widen")).toBeInTheDocument();
    const rows = screen.getAllByTestId("debt-scenario-credit-row");
    expect(rows).toHaveLength(3);
    for (const [index, label] of ["AAA & sovereign", "AA", "A & below"].entries()) {
      expect(rows[index]).toHaveTextContent(label);
    }
    expect(rows[0]).toHaveTextContent("spread +0.25%");
    expect(rows[1]).toHaveTextContent("spread +1.0%");
    expect(rows[2]).toHaveTextContent("spread +3.0%");
    expect(screen.queryByText(/need sign-off|Q15/)).not.toBeInTheDocument();
  });

  it("a scenario with no approved assumptions shows today's view", () => {
    render(<HypotheticalResultView result={noApprovedDebtScenario()} />);
    expect(screen.getByText("Per-asset-class assumption")).toBeInTheDocument();
    expect(screen.getByText("Existing bucket assumption for this fixture.")).toBeInTheDocument();
    expect(screen.queryByTestId("debt-scenario-rate-table")).not.toBeInTheDocument();
    expect(screen.queryByTestId("debt-scenario-credit-row")).not.toBeInTheDocument();
  });
});
