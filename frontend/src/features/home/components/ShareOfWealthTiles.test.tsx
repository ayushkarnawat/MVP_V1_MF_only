import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { fixture } from "../fixtures";
import type gre from "../fixtures/home_allocation_gre.json";
import { formatCompactRupees } from "../homeFormat";
import type { AllocationResponse } from "../types";
import { ShareOfWealthTiles } from "./ShareOfWealthTiles";

type GreAllocation = AllocationResponse & Omit<typeof gre, keyof AllocationResponse>;
const allocation = () => fixture<GreAllocation>("home_allocation_gre");
const TRACKED_NOTE = "Tracked wealth is the sum of what you have added so far. It becomes net worth once every asset class is live.";

describe("ShareOfWealthTiles (S5)", () => {
  it("shows the family shares with tracked-wealth wording and the not-yet-tracked tile", () => {
    render(<ShareOfWealthTiles data={allocation()} />);
    expect(screen.getByText("Gold")).toBeInTheDocument();
    expect(screen.getByText("19.4%")).toBeInTheDocument();
    expect(screen.getByText("Real Estate")).toBeInTheDocument();
    expect(screen.getByText("0.0%")).toBeInTheDocument();
    expect(screen.getByText(`of tracked wealth · ${formatCompactRupees("1010.00")} of ${formatCompactRupees("5212.00")}`)).toBeInTheDocument();
    expect(screen.getByText("of tracked wealth · net of loans")).toBeInTheDocument();
    expect(screen.getByText("Not yet tracked")).toBeInTheDocument();
    expect(screen.getByText("Equity, FDs")).toBeInTheDocument();
    expect(screen.getByText("add later to complete net worth")).toBeInTheDocument();
  });

  it("uses the selected member payload when the family data is replaced", () => {
    const { rerender } = render(<ShareOfWealthTiles data={allocation()} />);
    const member = allocation();
    member.scope = "member";
    member.member_id = member.members![0].id;
    member.members = null;
    member.total_value = "2000.00";
    member.tracked_wealth = "2000.00";
    member.by_source.gold = { manual: "0.00", mf_folios: "0.00", gold_inside_other_funds: "145.00" };
    member.classes = member.classes.map(row => row.key === "gold"
      ? { ...row, value: "145.00", percentage: "7.25" }
      : row.key === "equity" ? { ...row, value: "1855.00", percentage: "92.75" }
      : row.status === "live" ? { ...row, value: "0.00", percentage: "0.00" } : row);
    rerender(<ShareOfWealthTiles data={member} />);
    expect(screen.getByText("7.3%")).toBeInTheDocument();
    expect(screen.queryByText("19.4%")).toBeNull();
    expect(screen.getByText(`of tracked wealth · ${formatCompactRupees("145.00")} of ${formatCompactRupees("2000.00")}`)).toBeInTheDocument();
  });

  it("shows the mockup footnote only while footnotes is non-empty", () => {
    const data = allocation();
    const { rerender } = render(<ShareOfWealthTiles data={data} />);
    expect(screen.getByText(TRACKED_NOTE)).toBeInTheDocument();
    rerender(<ShareOfWealthTiles data={{ ...data, footnotes: [] }} />);
    expect(screen.queryByText(TRACKED_NOTE)).toBeNull();
  });

  it("shows the server's rough-entry note only when rough_entry_count is positive", () => {
    const data = allocation();
    const { rerender } = render(<ShareOfWealthTiles data={data} />);
    expect(screen.getByText("includes 1 rough entry")).toBeInTheDocument();
    rerender(<ShareOfWealthTiles data={{ ...data, rough_entry_count: 0, footnotes: [] }} />);
    expect(screen.queryByText("includes 1 rough entry")).toBeNull();
  });
});
