import { fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { debtHoldings } from "../fixtures/debtHoldings";
import { loaded } from "../testing";
import type { HoldingRow } from "../types";
import { HoldingsTable } from "./HoldingsTable";

function table(rows: HoldingRow[] = debtHoldings()) {
  return renderInShell(<HoldingsTable holdings={loaded(rows)} xirrByScheme={{}} sort={null}
    onSort={vi.fn()} query="" onAnalyse={vi.fn()} onCompareDistributors={vi.fn()} />,
  { path: "/portfolio/mutual-funds" });
}

describe("P5 holdings status", () => {
  it("shows the status chip per row", () => {
    table();
    expect(screen.getByRole("columnheader", { name: "Status" })).toBeInTheDocument();
    const expected = [
      ["P5-DELTA", "Matures Apr 2029"], ["P5-GAMMA", "Matures 12 Mar 2027"],
      ["P5-FRANKLIN", "Wound up"], ["P5-POCKET", "Side pocket"], ["P5-NO-PRICE", "No price"],
    ];
    for (const [id, text] of expected) {
      expect(within(screen.getByTestId(`row-${id}:p5-member`)).getByTestId("debt-holdings-status-chip"))
        .toHaveTextContent(text);
    }
    expect(within(screen.getByTestId("row-P5-BEACON:p5-member")).queryByTestId("debt-holdings-status-chip"))
      .not.toBeInTheDocument();
  });

  it("indents the side pocket under its fund", () => {
    const rows = debtHoldings();
    table([rows[6], ...rows.slice(0, 6), rows[7]]);
    const side = screen.getByTestId("debt-holdings-side-row");
    expect(side).toHaveTextContent("└ Side pocket (Segregated - 1)");
    expect(side.previousElementSibling).toBe(screen.getByTestId("row-P5-FRANKLIN:p5-member"));
  });

  it("shows the fund name on an orphan side pocket (parent not in the table)", () => {
    const rows = debtHoldings();
    const pocket = rows.find(r => r.scheme_id === "P5-POCKET")!;
    table([{ ...pocket, scheme_name: "Zeta Pocket Fund" }]);
    const side = screen.getByTestId("debt-holdings-side-row");
    expect(side).toHaveTextContent("Zeta Pocket Fund");
    expect(side).toHaveTextContent("Side pocket");
  });

  it("numbers two pockets of the same fund by their segregation date", () => {
    const rows = debtHoldings();
    const pocket = rows.find(r => r.scheme_id === "P5-POCKET")!;
    const parent = rows.find(r => r.scheme_id === "P5-FRANKLIN")!;
    const second = { ...pocket, scheme_id: "P5-POCKET-2", segregation: { ...pocket.segregation!, date: "2021-01-01" } };
    table([parent, second, pocket]);
    const sides = screen.getAllByTestId("debt-holdings-side-row");
    expect(sides[0]).toHaveTextContent("Segregated - 1");
    expect(sides[1]).toHaveTextContent("Segregated - 2");
  });

  it("no status column when no row has a status", () => {
    table(debtHoldings().slice(0, 3).map(({ status: _status, maturity_date: _date,
      maturity_approximate: _approximate, segregation: _segregation, ...row }) => row));
    expect(screen.queryByRole("columnheader", { name: "Status" })).not.toBeInTheDocument();
    expect(screen.queryByTestId("debt-holdings-status-chip")).not.toBeInTheDocument();
  });

  it("opens from the Side pocket chip, closes on Escape", () => {
    table();
    fireEvent.click(screen.getByRole("button", { name: /^Side pocket$/ }));
    expect(screen.getByRole("dialog", { name: "Side pocket: how the cost was split" })).toBeInTheDocument();
    expect(screen.getByTestId("debt-pocket-drawer")).toBeInTheDocument();
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("dialog", { name: "Side pocket: how the cost was split" })).not.toBeInTheDocument();
  });
});
