import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { fixture, IDS } from "../fixtures";
import { debtFunds } from "../fixtures/debtFund";
import type { CompositionResponse } from "../types";
import { TopHoldings } from "./TopHoldings";

describe("TopHoldings debt contract", () => {
  it("shows bond columns for a debt fund and equity columns otherwise", () => {
    const mount = (data: CompositionResponse) => render(<TopHoldings schemeId={data.scheme_id} composition={{ status: "ready", data, reason: null, error: null, retry: vi.fn() }} />);
    const { unmount } = mount(debtFunds.corporate.composition);
    const table = screen.getByTestId("debt-fund-bond-table");
    expect(within(table).getAllByRole("columnheader").map(header => header.textContent)).toEqual(["Instrument", "Rating", "Type", "Yield", "Matures", "% of fund"]);
    const first = within(table).getAllByRole("row")[1];
    for (const value of ["7.18% GOI 2033", "SOV", "G-Sec", "6.52%", "14 Aug 2033", "9.4%"]) expect(first).toHaveTextContent(value);
    expect(screen.getByText("All 64 holdings")).toBeInTheDocument();
    unmount();
    mount({ ...fixture<CompositionResponse>("composition"), scheme_id: IDS.scheme, kind: "equity" });
    expect(screen.queryByTestId("debt-fund-bond-table")).toBeNull();
    expect(screen.getByRole("heading", { name: "Top 10 Holdings (12 stocks)" })).toBeInTheDocument();
    expect(within(screen.getByTestId("top-col-1")).getAllByRole("button")).toHaveLength(5);
    expect(within(screen.getByTestId("top-col-2")).getAllByRole("button")).toHaveLength(5);
    expect(screen.getByTestId("top-row-1")).toHaveTextContent("Golden Stock 4");
    expect(screen.getByTestId("top-row-1")).toHaveTextContent("Healthcare");
  });

  it("renders two debt holdings with the same instrument name without a key warning", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    const data = structuredClone(debtFunds.corporate.composition);
    const first = data.bond_top10![0];
    data.bond_top10 = [first, { ...first }];
    render(<TopHoldings schemeId={data.scheme_id} composition={{ status: "ready", data, reason: null, error: null, retry: vi.fn() }} />);
    expect(within(screen.getByTestId("debt-fund-bond-table")).getAllByRole("row")).toHaveLength(3);
    expect(spy.mock.calls.some(call => String(call[0]).includes("same key"))).toBe(false);
    spy.mockRestore();
  });
});
