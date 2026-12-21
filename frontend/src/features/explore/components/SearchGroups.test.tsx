import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { exploreCopy } from "../exploreCopy";
import search from "../fixtures/search.json";
import empty from "../fixtures/search_empty.json";
import notHeld from "../fixtures/search_only_not_held.json";
import expanded from "../fixtures/search_with_managers_stocks.json";
import type { SearchResult } from "../types";
import { SearchGroups } from "./SearchGroups";

const golden: SearchResult = search as SearchResult;
const groups: SearchResult = { ...golden, your_funds: expanded.your_funds as SearchResult["your_funds"], total_matches: 2 };

it("groups held funds before all funds and badges only the held result", () => {
  render(<SearchGroups groups={groups} onSelectFund={vi.fn()} />);
  const held = screen.getByTestId("ex-search-group-your_funds");
  const all = screen.getByTestId("ex-search-group-all_funds");
  expect(held).toHaveTextContent(exploreCopy.yourFunds);
  expect(all).toHaveTextContent(exploreCopy.allFunds);
  expect(held.compareDocumentPosition(all) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(within(held).getByText(groups.your_funds[0].name)).toBeInTheDocument();
  expect(within(all).getByText(groups.all_funds[0].name)).toBeInTheDocument();
  expect(within(held).getByTestId("ex-held-badge")).toHaveTextContent(exploreCopy.heldBadge);
  expect(within(all).queryByTestId("ex-held-badge")).not.toBeInTheDocument();
});

it("omits the held group when only a fund that is not held matches", () => {
  render(<SearchGroups groups={notHeld as SearchResult} onSelectFund={vi.fn()} />);
  expect(screen.queryByText(exploreCopy.yourFunds)).not.toBeInTheDocument();
  expect(screen.queryByTestId("ex-search-group-your_funds")).not.toBeInTheDocument();
  expect(screen.getAllByRole("option")).toHaveLength(1);
  expect(screen.getByText(notHeld.all_funds[0].name)).toBeInTheDocument();
});

it("renders manager stock and fund house groups only when they have rows", () => {
  const { rerender } = render(<SearchGroups groups={golden} onSelectFund={vi.fn()} />);
  for (const key of ["managers", "stocks", "fund_houses"]) {
    expect(screen.queryByTestId(`ex-search-group-${key}`)).not.toBeInTheDocument();
  }
  rerender(<SearchGroups groups={expanded as SearchResult} onSelectFund={vi.fn()} />);
  for (const [key, label, name] of [
    ["managers", exploreCopy.fundManagers, expanded.managers[0].name],
    ["stocks", exploreCopy.stocks, expanded.stocks[0].name],
    ["fund_houses", exploreCopy.fundHouses, expanded.fund_houses[0].name],
  ]) {
    const group = screen.getByTestId(`ex-search-group-${key}`);
    expect(group).toHaveTextContent(label);
    expect(within(group).getByText(name)).toBeInTheDocument();
  }
  rerender(<SearchGroups groups={empty} onSelectFund={vi.fn()} />);
  expect(screen.queryAllByRole("option")).toHaveLength(0);
});

it("selects fund ids and stocks, and leaves manager and fund house rows inert", () => {
  const onSelectFund = vi.fn();
  const onSelectStock = vi.fn();
  render(<SearchGroups groups={expanded as SearchResult} onSelectFund={onSelectFund} onSelectStock={onSelectStock} />);
  fireEvent.click(screen.getByText(expanded.all_funds[0].name));
  expect(onSelectFund).toHaveBeenCalledExactlyOnceWith(expanded.all_funds[0].scheme_id);
  onSelectFund.mockClear();
  for (const key of ["managers", "fund_houses"]) {
    const option = within(screen.getByTestId(`ex-search-group-${key}`)).getByRole("option");
    expect(option).toHaveAttribute("aria-disabled", "true");
    fireEvent.click(option);
    fireEvent.keyDown(option, { key: "Enter" });
  }
  expect(onSelectFund).not.toHaveBeenCalled();
  expect(onSelectStock).not.toHaveBeenCalled();
  const stock = within(screen.getByTestId("ex-search-group-stocks")).getByRole("option");
  expect(stock).not.toHaveAttribute("aria-disabled");
  fireEvent.click(stock);
  expect(onSelectStock).toHaveBeenCalledExactlyOnceWith(expanded.stocks[0].isin);
});

it.each([
  ["your funds", exploreCopy.yourFunds, "Your funds"],
  ["all funds", exploreCopy.allFunds, "All funds"],
  ["funds", exploreCopy.funds, "FUNDS"],
  ["fund managers", exploreCopy.fundManagers, "FUND MANAGERS"],
  ["stocks", exploreCopy.stocks, "STOCKS"],
  ["fund houses", exploreCopy.fundHouses, "FUND HOUSES"],
  ["variant hint", exploreCopy.variantHint, "One row per fund. The plan is chosen on the fund page."],
])("keeps the %s wording verbatim", (_name, actual, expected) => {
  expect(actual).toBe(expected);
});
