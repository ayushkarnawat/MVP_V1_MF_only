import { fireEvent, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "../../individual-fund/fixtures/schema";
import { exploreNewsCopy as copy } from "../exploreCopy";
import golden from "../fixtures/updates.json";
import { fundUpdatesSchema } from "../types";
import type { FundUpdates } from "../types";
import { UpdateFilters } from "./UpdateFilters";

function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const counts = (checked(fundUpdatesSchema, golden) as FundUpdates).kind_counts;
afterEach(() => vi.restoreAllMocks());

it("renders the named group and six chips in order with All selected", () => {
  renderInShell(<UpdateFilters counts={counts} value={null} onChange={vi.fn()} />);
  const group = screen.getByRole("group", { name: (n: string) => n === copy.filtersLabel });
  expect(group).toBe(screen.getByTestId("ex-news-filters"));
  const chips = within(group).getAllByTestId("ex-news-chip");
  expect(chips.map(chip => chip.getAttribute("data-kind"))).toEqual(Object.keys(copy.chips));
  for (const [index, [kind, label]] of Object.entries(copy.chips).entries()) {
    expect(within(group).getByRole("button", { name: (n: string) => n === label })).toBe(chips[index]);
    expect(chips[index]).toHaveAttribute("aria-pressed", String(kind === "all"));
  }
  expect(within(group).queryByRole("button", { name: (n: string) => n === "Cost" || n === copy.kindLabels.other })).toBeNull();
});

it("does not notify its parent when an empty kind is pressed", () => {
  const onChange = vi.fn();
  renderInShell(<UpdateFilters counts={counts} value={null} onChange={onChange} />);
  const strategy = screen.getByRole("button", { name: (n: string) => n === copy.chips.strategy });
  expect(strategy).toHaveAttribute("aria-disabled", "true");
  fireEvent.click(strategy);
  expect(onChange).not.toHaveBeenCalled();
});

it("notifies Flows and then All with a null kind and reflects its controlled value", () => {
  const onChange = vi.fn();
  const view = renderInShell(<UpdateFilters counts={counts} value={null} onChange={onChange} />);
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.chips.flows }));
  expect(onChange.mock.calls).toEqual([["flows"]]);
  view.rerender(<UpdateFilters counts={counts} value="flows" onChange={onChange} />);
  expect(screen.getByRole("button", { name: (n: string) => n === copy.chips.flows })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByRole("button", { name: (n: string) => n === copy.chips.all })).toHaveAttribute("aria-pressed", "false");
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.chips.all }));
  expect(onChange.mock.calls).toEqual([["flows"], [null]]);
});
