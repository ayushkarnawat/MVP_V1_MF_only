import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { LotsTable } from "./LotsTable";
import { report, unknownDates } from "../fixtures/taxGainsFixtures";
it("07/2 keeps unknown lots separate from the three counted sales", () => {
  render(<LotsTable parts={unknownDates.data.parts} view="realised" onViewChange={vi.fn()} />);
  const rows = screen.getAllByTestId("mf-tg-lot-row"); expect(rows).toHaveLength(4);
  expect(within(rows[0]).getByRole("cell", { name: "LT · grandfathered" })).toBeInTheDocument();
  expect(within(rows[1]).getByRole("cell", { name: /^LT$/ })).toBeInTheDocument();
  expect(within(rows[2]).getByRole("cell", { name: /^ST$/ })).toBeInTheDocument();
  expect(rows[3]).toHaveTextContent("Needs date");
  expect(rows[3]).toHaveTextContent("Unknown");
});
it("switches to unrealised headers without calling a sale a valuation", () => {
  const onViewChange = vi.fn(); const { rerender } = render(<LotsTable parts={report.data.parts} view="realised" onViewChange={onViewChange} />);
  fireEvent.click(screen.getByRole("button", { name: "Unrealised" })); expect(onViewChange).toHaveBeenCalledWith("unrealised");
  rerender(<LotsTable parts={report.data.parts} view="unrealised" onViewChange={onViewChange} />);
  expect(screen.getByRole("columnheader", { name: "Value" })).toBeInTheDocument(); expect(screen.getByRole("columnheader", { name: "Long-term on" })).toBeInTheDocument();
  expect(screen.queryByRole("columnheader", { name: "Sold" })).toBeNull();
});
