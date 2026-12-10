import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { goldCopy as copy } from "./goldCopy";
import split from "./fixtures/gold_split_row.json";
import { QuickCapture } from "./QuickCapture";
import { UnitSplitRow } from "./UnitSplitRow";

afterEach(cleanup);

it("quick capture chips 1, 2, 5, 8, 10, 20, 50, 100 g (V4)", () => {
  const memberId = "00000000-0000-0000-0000-000000000066";
  const onSubmit = vi.fn();
  render(<QuickCapture memberId={memberId} onSubmit={onSubmit} onSkip={vi.fn()} />);
  for (const grams of ["1", "2", "5", "8", "10", "20", "50", "100"]) {
    fireEvent.click(screen.getByRole("button", { name: grams + " g", exact: true }));
    fireEvent.click(screen.getByRole("button", { name: "Add to my net worth" }));
    expect(onSubmit).toHaveBeenLastCalledWith({ member_id: memberId, grams });
  }
  const bands = [
    ["Under 50 g", "Under 50 g"], ["50–100 g", "50 to 100 g"],
    ["100–250 g", "100 to 250 g"], ["250–500 g", "250 to 500 g"], ["500 g+", "500 g+"],
  ];
  for (const [label, key] of bands) {
    fireEvent.click(screen.getByRole("button", { name: label, exact: true }));
    expect(screen.getByRole("button", { name: label, exact: true })).toHaveAttribute("aria-pressed", "true");
    if (label === "500 g+") expect(screen.getByTestId("gd-capture-preview")).toHaveTextContent("600 g");
    fireEvent.click(screen.getByRole("button", { name: "Add to my net worth" }));
    expect(onSubmit).toHaveBeenLastCalledWith({ member_id: memberId, grams: key });
  }
  expect(screen.getByRole("button", { name: "None", exact: true })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Type a number", exact: true })).toBeInTheDocument();
});

it('split row "Units adjusted for 10:1 split on 6 Feb" is visible (W3)', () => {
  const onReport = vi.fn();
  render(<UnitSplitRow data={split} onReport={onReport} />);
  const table = screen.getByRole("table", { name: "Transactions" });
  const row = within(table).getByTestId("gd-split-row");
  expect(row.tagName).toBe("TR");
  expect(row).toHaveTextContent(copy.todoCopy.unitSplit.replace("{ratio}", "10:1").replace("{date}", "6 Feb"));
  expect(row).toHaveTextContent("added by Unifolio, not by you");
  expect(row).toHaveTextContent("+36,000");
  expect(within(row).getAllByRole("cell").slice(-2).map(cell => cell.textContent)).toEqual(["–", "–"]);
  expect(row).toHaveClass("bg-[var(--info-bg)]");
  expect(within(table).getAllByText("Purchase")).toHaveLength(2);
  expect(screen.getByTestId("gd-split-banner")).toHaveTextContent(split.banner);
  fireEvent.click(screen.getByRole("button", { name: copy.todoCopy.splitHelp }));
  expect(onReport).toHaveBeenCalledOnce();
});
