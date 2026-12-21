import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatCompactRupees, formatGrams, formatPercent, formatRupees } from "../../lib/format";
import { formatDataDate } from "../../lib/dataDates";
import { goldCopy as copy } from "./goldCopy";
import family from "./fixtures/gold_dashboard_family.json";
import member from "./fixtures/gold_dashboard_member.json";
import empty from "./fixtures/gold_empty.json";
import rough from "./fixtures/gold_dashboard_rough.json";
import unavailable from "./fixtures/gold_dashboard_unavailable.json";
import { GoldDashboardPage } from "./GoldDashboardPage";
import { GoldTiles } from "./GoldTiles";
import { GoldHoldingsTable } from "./GoldHoldingsTable";
import { GoldAllocationDonut } from "./GoldAllocationDonut";
import { GoldEmptyState } from "./GoldEmptyState";
import { GoldFilters } from "./GoldFilters";
import { GoldDisclaimer } from "./GoldDisclaimer";

afterEach(cleanup);

const actions = {
  onAddGold: vi.fn(), onImportStatement: vi.fn(), onOpenHolding: vi.fn(),
  onAddCost: vi.fn(), onRetry: vi.fn(),
};

it("gd-dashboard renders eight tiles in drawn order", () => {
  const onAddGold = vi.fn();
  const view = render(<GoldDashboardPage data={family} {...actions} onAddGold={onAddGold} />);
  const tiles = screen.getAllByTestId("gd-dashboard-tile");
  expect(tiles).toHaveLength(8);
  expect(tiles.map(tile => within(tile).getByTestId("gd-dashboard-tile-label").textContent)).toEqual(copy.tiles);
  for (const [index, value] of [[0, family.tiles.total_value], [1, family.tiles.invested], [2, family.tiles.profit_loss]] as const) {
    expect(within(tiles[index]).getByTestId("gd-dashboard-tile-value")).toHaveTextContent(formatCompactRupees(value));
  }
  expect(within(tiles[3]).getByTestId("gd-dashboard-tile-value")).toHaveTextContent(formatPercent(family.tiles.xirr, { digits: 2 }));
  expect(within(tiles[4]).getByTestId("gd-dashboard-tile-value")).toHaveTextContent(formatGrams(family.tiles.gold_quantity));
  expect(within(tiles[5]).getByTestId("gd-dashboard-tile-value")).toHaveTextContent(formatRupees(family.tiles.sgb_interest_received));
  const share = within(tiles[6]).getByTestId("gd-dashboard-tile-value");
  expect(share.textContent).toBe("–");
  expect(share).toHaveAttribute("title", expect.stringMatching(/\S/));
  const maturity = family.tiles.next_sgb_maturity;
  expect(within(tiles[7]).getByTestId("gd-dashboard-tile-value")).toHaveTextContent(new Intl.DateTimeFormat("en-IN", { month: "short", year: "numeric", timeZone: "UTC" }).format(new Date(maturity)));
  expect(screen.getByRole("heading", { name: copy.title })).toBeInTheDocument();
  expect(screen.getByTestId("gx-price-source-line")).toHaveTextContent(formatDataDate("goldRate", family.price.as_of));
  expect(screen.getByTestId("gx-price-source-line")).toHaveTextContent(copy.rateSource);
  expect(screen.getByTestId("gd-dashboard-allocation")).toBeInTheDocument();
  expect(screen.getByTestId("gd-dashboard-filters")).toBeInTheDocument();
  expect(screen.getByText(copy.disclaimer)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: copy.add }));
  expect(onAddGold).toHaveBeenCalledOnce();
  view.unmount();
  const tileView = render(<GoldTiles tiles={family.tiles} />);
  expect(screen.getAllByTestId("gd-dashboard-tile")).toHaveLength(8);
  tileView.unmount();
  render(<GoldDisclaimer />);
  expect(screen.getByText(copy.disclaimer)).toBeInTheDocument();
});

it("holdings table has columns Holding, Owner, Qty, Invested, Value, Return, XIRR", () => {
  const onOpenHolding = vi.fn();
  render(<GoldHoldingsTable holdings={family.holdings} tiles={family.tiles} showFamilyTotal={true} onOpenHolding={onOpenHolding} />);
  const table = within(screen.getByRole("table"));
  expect(table.getAllByRole("columnheader").map(cell => cell.textContent).filter(Boolean)).toEqual(copy.columns);
  const rows = table.getAllByTestId("gd-dashboard-holding");
  expect(rows).toHaveLength(family.holdings.length);
  for (const [index, holding] of family.holdings.entries()) {
    const row = within(rows[index]);
    expect(row.getByText(holding.name)).toBeInTheDocument();
    for (const owner of holding.owners) expect(row.getByText(owner.name)).toBeInTheDocument();
    const cells = row.getAllByRole("cell");
    expect(cells[3]).toHaveTextContent(formatCompactRupees(holding.invested));
    expect(cells[4]).toHaveTextContent(formatCompactRupees(holding.value));
    expect(cells[5]).toHaveTextContent(formatPercent(holding.return_pct));
    expect(cells[6]).toHaveTextContent(formatPercent(holding.xirr));
  }
  const total = within(table.getByText("Family total").closest("tr")!);
  expect(total.getAllByRole("cell")[3]).toHaveTextContent(formatCompactRupees(family.tiles.invested));
  expect(total.getAllByRole("cell")[4]).toHaveTextContent(formatCompactRupees(family.tiles.total_value));
  expect(total.getAllByRole("cell")[6]).toHaveTextContent(formatPercent(family.tiles.xirr));
  fireEvent.click(rows[0]);
  expect(onOpenHolding).toHaveBeenCalledWith(family.holdings[0].id);
});

it("returns footnote shown when excluded_count > 0 (W1)", () => {
  const onAddCost = vi.fn();
  const view = render(<GoldDashboardPage data={rough} {...actions} onAddCost={onAddCost} />);
  const footnote = within(screen.getByTestId("gx-returns-footnote"));
  expect(footnote.getByText(new RegExp("Returns exclude " + rough.excluded_count + " holdings without a cost"))).toBeInTheDocument();
  expect(screen.getByTestId("gx-returns-footnote")).toHaveTextContent(formatCompactRupees(rough.excluded_value));
  expect(within(screen.getAllByTestId("gd-dashboard-tile")[0]).getByTestId("gd-dashboard-tile-value")).toHaveTextContent(formatCompactRupees(rough.tiles.total_value));
  fireEvent.click(footnote.getByRole("button", { name: "Add a cost" }));
  expect(onAddCost).toHaveBeenCalledOnce();
  view.rerender(<GoldDashboardPage data={family} {...actions} />);
  expect(screen.queryByTestId("gx-returns-footnote")).not.toBeInTheDocument();
});

it('rough row shows "about 175 g" and "–" in Invested, Return, XIRR', () => {
  render(<GoldDashboardPage data={rough} {...actions} />);
  const rows = screen.getAllByTestId("gd-dashboard-holding");
  const locker = within(screen.getByText("Locker gold").closest("tr")!);
  expect(locker.getByText("about 175 g")).toBeInTheDocument();
  expect(locker.getByTestId("gx-status-chip")).toHaveTextContent("Rough");
  const giftRow = screen.getByText("Grandmother's bangles").closest("tr")!;
  const gift = within(giftRow);
  expect(gift.getByText(formatGrams("48"))).toBeInTheDocument();
  expect(gift.getByTestId("gx-status-chip")).toHaveTextContent(/since received/);
  for (const row of [locker, gift]) {
    const cells = row.getAllByRole("cell");
    for (const index of [3, 5, 6]) expect(cells[index].textContent).toBe("–");
  }
  for (const row of rows.filter(row => row !== giftRow)) expect(within(row).queryByText(/since received/)).not.toBeInTheDocument();
});

it("empty state G2 shows add buttons and no table", () => {
  const onAddGold = vi.fn();
  const onImportStatement = vi.fn();
  const view = render(<GoldEmptyState onAddGold={onAddGold} onImportStatement={onImportStatement} />);
  expect(screen.getByRole("heading", { name: "Track every gram your family owns" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: copy.add }));
  expect(onAddGold).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByRole("button", { name: "Import a statement" }));
  expect(onImportStatement).toHaveBeenCalledOnce();
  expect(screen.getByRole("button", { name: /Upload a demat statement/ })).toBeDisabled();
  expect(screen.getByText("Coming soon")).toBeInTheDocument();
  view.unmount();
  render(<GoldDashboardPage data={empty} {...actions} />);
  expect(screen.getByText("Nothing added yet")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Track every gram your family owns" })).toBeInTheDocument();
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
  expect(screen.queryByTestId("gd-dashboard-tile")).not.toBeInTheDocument();
});

it("one member and one type filter (G1b) narrows the table", () => {
  const onTypeChange = vi.fn();
  const filters = render(<GoldFilters type="all" onTypeChange={onTypeChange} />);
  for (const name of ["All", "SGB", "ETF", "Fund", "Physical"]) expect(screen.getByRole("button", { name })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "SGB" }));
  expect(onTypeChange).toHaveBeenCalledWith("sgb");
  filters.unmount();
  const view = render(<GoldDashboardPage data={family} {...actions} />);
  for (const [name, type] of [["SGB", "sgb"], ["ETF", "etf"], ["Fund", "fund"], ["Physical", "physical"]] as const) {
    fireEvent.click(screen.getByRole("button", { name }));
    expect(screen.getByRole("button", { name })).toHaveAttribute("aria-pressed", "true");
    const expected = family.holdings.filter(holding => holding.gold_type === type);
    expect(screen.getAllByTestId("gd-dashboard-holding")).toHaveLength(expected.length);
    for (const holding of family.holdings) {
      if (holding.gold_type === type) expect(screen.getByText(holding.name)).toBeInTheDocument();
      else expect(screen.queryByText(holding.name)).not.toBeInTheDocument();
    }
    expect(screen.queryByText("Family total")).not.toBeInTheDocument();
    expect(screen.getAllByTestId("gd-dashboard-allocation-segment").map(segment => segment.getAttribute("data-gold-type"))).toEqual([type]);
  }
  fireEvent.click(screen.getByRole("button", { name: "All" }));
  expect(screen.getAllByTestId("gd-dashboard-holding")).toHaveLength(family.holdings.length);
  expect(screen.getByText("Family total")).toBeInTheDocument();
  view.rerender(<GoldDashboardPage data={member} {...actions} />);
  fireEvent.click(screen.getByRole("button", { name: "SGB" }));
  expect(screen.getAllByTestId("gd-dashboard-holding")).toHaveLength(member.holdings.length);
  expect(screen.getByText(member.holdings[0].name)).toBeInTheDocument();
  expect(screen.queryByText("Family total")).not.toBeInTheDocument();
  expect(within(screen.getAllByTestId("gd-dashboard-tile")[0]).getByTestId("gd-dashboard-tile-value")).toHaveTextContent(formatCompactRupees(member.tiles.total_value));
  view.unmount();
  render(<GoldAllocationDonut typeSplit={family.type_split} />);
  expect(screen.getAllByTestId("gd-dashboard-allocation-segment")).toHaveLength(family.type_split.length);
  for (const split of family.type_split) expect(screen.getByTestId("gd-dashboard-allocation")).toHaveTextContent(formatCompactRupees(split.value));
});

it("loading, partial, error states (S8)", () => {
  const onRetry = vi.fn();
  const view = render(<GoldDashboardPage data={null} status="loading" {...actions} onRetry={onRetry} />);
  expect(screen.getByTestId("gd-dashboard-loading")).toBeInTheDocument();
  expect(screen.queryByTestId("gd-dashboard-tile")).not.toBeInTheDocument();
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
  view.rerender(<GoldDashboardPage data={unavailable} {...actions} onRetry={onRetry} />);
  expect(screen.getAllByTestId("gd-dashboard-holding")).toHaveLength(unavailable.holdings.length);
  for (const index of [0, 3, 4]) {
    const value = within(screen.getAllByTestId("gd-dashboard-tile")[index]).getByTestId("gd-dashboard-tile-value");
    expect(value.textContent).toBe("–");
    expect(value).toHaveAttribute("title", expect.stringMatching(/\S/));
  }
  expect(within(screen.getAllByTestId("gd-dashboard-tile")[1]).getByTestId("gd-dashboard-tile-value")).toHaveTextContent(formatCompactRupees(unavailable.tiles.invested));
  for (const holding of unavailable.holdings.filter(holding => holding.gold_type === "physical")) {
    const cells = within(screen.getByText(holding.name).closest("tr")!).getAllByRole("cell");
    expect(cells[4].textContent).toBe("–");
    expect(cells[4]).toHaveAttribute("title", "Price unavailable. Add your jeweller's quote.");
  }
  expect(screen.queryByTestId("gx-price-source-line")).not.toBeInTheDocument();
  view.rerender(<GoldDashboardPage data={null} status="error" {...actions} onRetry={onRetry} />);
  expect(screen.getByTestId("gd-dashboard-error")).toHaveTextContent("We could not load your gold. Your data is safe.");
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(onRetry).toHaveBeenCalledOnce();
});

it("header_and_card_use_the_same_date", () => {
  const mismatched = {
    ...family,
    as_of: "2026-12-17",
    price: { ...family.price, as_of: "2026-12-16" },
  };
  render(<GoldDashboardPage data={mismatched} {...actions} />);
  expect(screen.getByTestId("gx-price-source-line")).toHaveTextContent("16 Dec 2026");
  const heroTile = screen.getAllByTestId("gd-dashboard-tile")[0];
  expect(heroTile).toHaveTextContent("16 Dec 2026");
  expect(heroTile).not.toHaveTextContent("17 Dec 2026");
});
