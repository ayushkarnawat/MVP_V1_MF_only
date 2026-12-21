import { fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { debtFunds } from "../fixtures/debtFund";
import { FundAllocation } from "./FundAllocation";

vi.mock("@/components/ui/charts", () => ({
  PieChart: ({ children }: { children?: ReactNode }) => <div>{children}</div>,
  PieSlice: () => null,
}));

describe("FundAllocation debt contract", () => {
  it("shows Rating Instrument Maturity tabs for a debt fund", () => {
    const data = debtFunds.corporate.composition;
    render(<FundAllocation composition={{ status: "ready", data, reason: null, error: null, retry: vi.fn() }} currentValue={null} />);
    const tabs = screen.getAllByTestId("debt-fund-allocation-tab");
    expect(tabs.map(tab => tab.textContent)).toEqual(["Rating", "Instrument", "Maturity"]);
    expect(tabs[0]).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("AAA & A1+")).toBeInTheDocument();
    fireEvent.click(tabs[1]);
    expect(tabs[1]).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("Corporate bonds")).toBeInTheDocument();
    fireEvent.click(tabs[2]);
    expect(tabs[2]).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("1 to 3 years")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Market Cap" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Sector" })).toBeNull();
  });
});
