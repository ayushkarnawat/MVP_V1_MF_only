import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatDate, formatPercent, formatRupees } from "../../lib/format";
import past from "./fixtures/gold_past.json";
import reminders from "./fixtures/gold_reminders_three.json";
import { PastHoldingsTab } from "./PastHoldingsTab";
import { GoldRemindersPanel } from "./GoldRemindersPanel";

afterEach(cleanup);

it("Past holdings tab lists sold and redeemed (G13)", () => {
  render(<PastHoldingsTab data={past} />);
  const table = within(screen.getByRole("table", { name: "Past holdings" }));
  expect(table.getAllByRole("columnheader").map(cell => cell.textContent)).toEqual(["Holding", "Owner", "Sold on", "Invested", "Sale proceeds", "Realised", "XIRR"]);
  const rows = table.getAllByRole("row").slice(1);
  expect(rows).toHaveLength(past.holdings.length);
  past.holdings.forEach((holding, index) => {
    const cells = within(rows[index]).getAllByRole("cell");
    expect(cells[0]).toHaveTextContent(holding.name);
    expect(cells[1]).toHaveTextContent(holding.owners[0].name);
    // PastResponse has no sale date or proceeds: never display its zero current value as proceeds.
    expect(cells[2]).toHaveTextContent(/^—$/);
    expect(cells[3]).toHaveTextContent(formatRupees(holding.invested));
    expect(cells[4]).toHaveTextContent(/^—$/);
    expect(cells[5]).toHaveTextContent(formatRupees(holding.gain));
    expect(cells[6]).toHaveTextContent(formatPercent(holding.xirr));
  });
});

it('reminders panel shows three kinds and "Remind me" (G14)', () => {
  const onRemindMe = vi.fn();
  render(<GoldRemindersPanel data={reminders} onRemindMe={onRemindMe} />);
  expect(screen.getByText(/Coming up/)).toBeInTheDocument();
  for (const reminder of reminders.reminders) {
    const row = within(screen.getByTestId("gd-reminders-" + reminder.kind));
    expect(row.getByText(reminder.message)).toBeInTheDocument();
    expect(row.getByText(formatDate(reminder.date))).toBeInTheDocument();
    if (!reminder.opt_in_required) expect(row.queryByRole("button", { name: "Remind me" })).not.toBeInTheDocument();
  }
  expect(screen.getAllByRole("button", { name: "Remind me" })).toHaveLength(1);
  expect(onRemindMe).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Remind me" }));
  expect(onRemindMe).toHaveBeenCalledWith({ holding_id: reminders.holding_id, kind: "sgb_early_exit", date: "2026-10-28" });
});

it("past_holdings_empty_shows_sentence_and_no_table_headers", () => {
  render(<PastHoldingsTab data={{ ...past, holdings: [] }} />);
  expect(screen.getByTestId("gd-past-empty")).toHaveTextContent("No past holdings yet.");
  expect(screen.queryByRole("columnheader")).not.toBeInTheDocument();
});

it("past_holdings_with_rows_unchanged", () => {
  render(<PastHoldingsTab data={past} />);
  expect(screen.queryByTestId("gd-past-empty")).not.toBeInTheDocument();
  expect(screen.getAllByRole("columnheader")).toHaveLength(7);
});
