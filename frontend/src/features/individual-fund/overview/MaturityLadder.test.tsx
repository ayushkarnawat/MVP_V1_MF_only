import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { debtFunds } from "../fixtures/debtFund";
import { MaturityLadder } from "./MaturityLadder";

describe("MaturityLadder", () => {
  it("uses day labels for a liquid fund", () => {
    render(<MaturityLadder composition={debtFunds.liquid.composition} />);
    expect(screen.getByText("Maturity ladder")).toBeInTheDocument();
    expect(screen.getByText("When the fund's bonds pay back")).toBeInTheDocument();
    const rows = screen.getAllByTestId("debt-fund-ladder-row");
    expect(rows).toHaveLength(4);
    ["Under 30 days", "30 to 91 days", "Over 91 days", "Cash & TREPS"].forEach((label, index) => expect(rows[index]).toHaveTextContent(label));
    ["46%", "49%", "0%", "5%"].forEach((share, index) => expect(rows[index]).toHaveTextContent(share));
    expect(screen.queryByText("Under 1 year")).toBeNull();
  });

  it("year labels otherwise", () => {
    render(<MaturityLadder composition={debtFunds.corporate.composition} />);
    const rows = screen.getAllByTestId("debt-fund-ladder-row");
    expect(rows).toHaveLength(6);
    ["Under 1 year", "1 to 3 years", "3 to 5 years", "5 to 10 years", "Over 10 years", "Cash & TREPS"].forEach((label, index) => expect(rows[index]).toHaveTextContent(label));
    ["14%", "38%", "27%", "15%", "2%", "4%"].forEach((share, index) => expect(rows[index]).toHaveTextContent(share));
    expect(screen.queryByText("Under 30 days")).toBeNull();
  });
});
