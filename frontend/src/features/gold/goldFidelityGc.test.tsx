import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import physical from "./fixtures/gold_holding_physical.json";
import locker from "./fixtures/gold_locker_rows.json";
import split from "./fixtures/gold_split_row.json";
import { LockerList } from "./LockerList";
import { PhysicalGoldStep } from "./PhysicalGoldStep";
import { UnitSplitRow } from "./UnitSplitRow";

afterEach(cleanup);

const members = [
  { id: "00000000-0000-0000-0000-000000000065", name: "Mr X" },
  { id: "00000000-0000-0000-0000-000000000066", name: "Mrs X" },
];

it("formats per-unit prices with paise and shows Units adjusted chip (W3-1, W3-2)", () => {
  render(<UnitSplitRow data={split} onReport={vi.fn()} />);
  const table = screen.getByRole("table", { name: "Transactions" });
  expect(table).toHaveTextContent("₹58.20");
  expect(table).toHaveTextContent("₹71.40");
  expect(table).toHaveTextContent("₹6.65 avg");
  expect(table).toHaveTextContent("₹87,300");
  expect(table).toHaveTextContent("₹2,65,800");
  const adjustedRow = within(table).getByTestId("gd-split-row");
  expect(adjustedRow).toHaveTextContent("Units adjusted");
});

it("highlights matching preset for free-text name and shows estimated cost auto field (V2-1, V2-2)", () => {
  const value = {
    ...locker.pieces[0],
    name: physical.holding.name,
    gross_weight_g: physical.gross_weight_g,
    cost_basis_kind: "estimated_from_rate",
    acquired_on: "2015-01-01",
  };
  render(
    <PhysicalGoldStep
      value={value}
      members={members}
      preview={{
        ...physical,
        estimated_cost: "163100",
        estimated_cost_formula: "54.96 g fine × ₹2,650 / g × 1.12 making",
      }}
      onChange={vi.fn()}
    />,
  );
  expect(screen.getByRole("button", { name: "Necklace" })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByLabelText("Bought around").tagName).toBe("SELECT");
  expect(screen.getByText("~ ₹1,63,100")).toBeInTheDocument();
  expect(screen.getByText("54.96 g fine × ₹2,650 / g × 1.12 making")).toBeInTheDocument();
});

it("bands the locker total row (V3-1)", () => {
  render(
    <LockerList
      pieces={locker.pieces}
      members={members}
      values={locker.values}
      totals={{ gross_grams: locker.gross_grams, value: locker.total_value }}
      onChange={vi.fn()}
      onSave={vi.fn()}
      onCancel={vi.fn()}
    />,
  );
  expect(screen.getByTestId("gd-locker-total")).toHaveClass("bg-[var(--ui-card)]");
});
