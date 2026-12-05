import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { debtFunds } from "../fixtures/debtFund";
import { CreditQualityBar } from "./CreditQualityBar";

describe("CreditQualityBar", () => {
  it("renders a stacked bar and legend that sum to 100", () => {
    render(<CreditQualityBar composition={debtFunds.corporate.composition} />);
    expect(screen.getByText("Credit quality")).toBeInTheDocument();
    expect(screen.getByText("Share of the fund")).toBeInTheDocument();
    const bar = screen.getByTestId("debt-fund-credit-bar");
    const shares = [22, 63, 9, 2, 4];
    expect(Array.from(bar.children).map(segment => (segment as HTMLElement).style.width)).toEqual(shares.map(share => `${share}%`));
    expect(shares.reduce((sum, share) => sum + share, 0)).toBe(100);
    for (const label of ["Sovereign", "AAA & A1+", "AA", "A & below", "Cash & TREPS"]) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
    for (const share of shares) expect(screen.getByText(`${share}%`)).toBeInTheDocument();
  });

  it("rounds legend percentages to whole numbers", () => {
    const composition = structuredClone(debtFunds.corporate.composition);
    composition.allocation_rating![0].percentage = "22.4000";
    render(<CreditQualityBar composition={composition} />);
    expect(screen.getByText("22%")).toBeInTheDocument();
  });
});
