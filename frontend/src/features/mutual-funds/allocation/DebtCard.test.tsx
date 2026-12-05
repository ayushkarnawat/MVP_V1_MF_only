import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { yourDebt } from "../fixtures/yourDebt";
import { DebtCard } from "./DebtCard";

describe("DebtCard", () => {
  it("shows four tiles and the by-type bars", () => {
    render(<DebtCard data={yourDebt()} />);
    const card = within(screen.getByTestId("debt-card"));
    expect(card.getByText("Your debt")).toBeInTheDocument();
    const tiles = card.getAllByTestId("debt-card-tile");
    expect(tiles).toHaveLength(4);
    [["Weighted YTM", "7.02%"], ["Weighted mod. duration", "1.90 yrs"],
      ["AAA & sovereign", "88%"], ["If rates rise 1%", "81,700"]].forEach(([label, value], index) => {
      expect(tiles[index]).toHaveTextContent(label);
      expect(tiles[index]).toHaveTextContent(value);
    });
    const bars = card.getAllByTestId("debt-card-bar");
    expect(bars).toHaveLength(6);
    [["Overnight & liquid", "₹14.2 L", "33%"], ["Money market", "₹5.1 L", "12%"],
      ["Short term", "₹8.6 L", "20%"], ["Medium & long", "₹8.4 L", "19%"],
      ["Target maturity", "₹5.0 L", "12%"], ["Government", "₹1.7 L", "4%"]].forEach(([label, value, share], index) => {
      expect(bars[index]).toHaveTextContent(label);
      expect(bars[index]).toHaveTextContent(value);
      expect(bars[index]).toHaveTextContent(share);
    });
    for (const name of ["Debt type", "Credit quality", "Maturity"]) {
      expect(card.getByRole("button", { name })).toBeInTheDocument();
    }
  });

  it("rate estimate tile is negative and labelled", () => {
    render(<DebtCard data={yourDebt()} />);
    const tile = screen.getAllByTestId("debt-card-tile").find(row => within(row).queryByText("If rates rise 1%"));
    expect(tile).toBeDefined();
    expect(tile).toHaveTextContent(/[-−]₹81,700/);
    expect(screen.getByText("The rate estimate uses each fund's modified duration; it ignores convexity and credit moves and is not a forecast.")).toBeInTheDocument();
  });

  it("view switch changes the bars", () => {
    render(<DebtCard data={yourDebt()} />);
    fireEvent.click(screen.getByRole("button", { name: "Credit quality" }));
    const bars = screen.getAllByTestId("debt-card-bar");
    expect(bars).toHaveLength(5);
    [["Sovereign", "31%"], ["AAA & A1+", "57%"], ["AA", "7%"],
      ["A & below", "1%"], ["Cash & TREPS", "4%"]].forEach(([label, share], index) => {
      expect(bars[index]).toHaveTextContent(label);
      expect(bars[index]).toHaveTextContent(share);
    });
    expect(screen.queryByText("Overnight & liquid")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Debt type" }));
    expect(screen.getAllByTestId("debt-card-bar")).toHaveLength(6);
    expect(screen.getByText("Overnight & liquid")).toBeInTheDocument();
  });

  it("hidden when the member has no debt funds", () => {
    render(<DebtCard data={null} />);
    expect(screen.queryByTestId("debt-card")).not.toBeInTheDocument();
    expect(screen.queryByText("Your debt")).not.toBeInTheDocument();
  });

  it("coverage text names missing files", () => {
    const data = yourDebt();
    const { rerender } = render(<DebtCard data={data} />);
    expect(screen.getByText("₹43.0 L across 9 funds · look-through of 8 (1 FMP file missing)")).toBeInTheDocument();
    rerender(<DebtCard data={{ ...data, coverage: { funds_total: 9, funds_looked_through: 7 } }} />);
    expect(screen.queryByText(/look-through of 8/)).not.toBeInTheDocument();
    expect(screen.getByText(/look-through of 7/)).toBeInTheDocument();
  });
});
