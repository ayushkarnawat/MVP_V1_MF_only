import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { yourDebt, yourDebtCreditFunds } from "../fixtures/yourDebt";
import { DebtDrill } from "./DebtDrill";

describe("DebtDrill", () => {
  it("lists funds holding AA or lower in rupees", () => {
    render(<DebtDrill data={yourDebt()} funds={yourDebtCreditFunds()} />);
    expect(screen.getByText("Your debt · Credit quality")).toBeInTheDocument();
    const table = within(screen.getByTestId("debt-drill-table"));
    for (const name of ["AA and below, by fund", "Debt type", "Your money in AA or lower", "Share of fund"]) {
      expect(table.getByRole("columnheader", { name })).toBeInTheDocument();
    }
    const rows = table.getAllByRole("row").slice(1);
    expect(rows).toHaveLength(3);
    [["Alpha Corporate Bond", "Medium & long", "₹84,300", "11%"],
      ["Crest Credit Risk", "Credit risk", "₹1,62,900", "58%"],
      ["Delta Short Term", "Short term", "₹41,200", "6%"]].forEach((values, index) => {
      values.forEach(value => expect(rows[index]).toHaveTextContent(value));
    });
  });
});
