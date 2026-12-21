import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { debtFunds } from "../fixtures/debtFund";
import { DebtStateNotes } from "./DebtStateNotes";

describe("DebtStateNotes", () => {
  it("partial data state shows the late-file banner with the date", () => {
    render(<DebtStateNotes composition={debtFunds.partial.composition} />);
    expect(screen.getByTestId("debt-fund-late-banner")).toHaveTextContent("October's file from Alpha Mutual Fund is not in yet. Holdings and credit quality are from 30 Sep 2026.");
    expect(screen.getAllByTestId("debt-fund-state-row").length).toBeGreaterThan(0);
    expect(screen.getByText("Where each number comes from")).toBeInTheDocument();
  });

  it("shows the no-file reason without zero-filled cards", () => {
    render(<DebtStateNotes composition={debtFunds.noFile.composition} />);
    expect(screen.getByTestId("debt-fund-state-row")).toHaveTextContent("We don't hold a portfolio file for this kind of fund yet.");
    expect(screen.queryByTestId("debt-fund-late-banner")).toBeNull();
    expect(screen.queryByText("0%")).toBeNull();
  });
});
