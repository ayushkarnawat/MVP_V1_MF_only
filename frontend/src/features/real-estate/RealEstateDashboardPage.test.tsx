import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatCompactRupees, formatPercent } from "../../lib/format";
import { realEstateCopy as copy } from "./realEstateCopy";
import family from "./fixtures/re_dashboard_family.json";
import empty from "./fixtures/re_empty.json";
import growth from "./fixtures/re_growth.json";
import { RealEstateDashboardPage } from "./RealEstateDashboardPage";
import { RealEstateTiles } from "./RealEstateTiles";
import { RealEstateEmptyState } from "./RealEstateEmptyState";

afterEach(cleanup);

it("property dashboard tiles and cards (R1)", () => {
  const onAddProperty = vi.fn();
  const onOpenProperty = vi.fn();
  const view = render(<RealEstateDashboardPage data={family} growth={growth} onAddProperty={onAddProperty} onOpenProperty={onOpenProperty} />);
  const tiles = screen.getAllByTestId("re-dashboard-tile");
  expect(tiles.map(tile => within(tile).getByTestId("re-dashboard-tile-label").textContent)).toEqual([
    ...copy.tiles, "Overall appreciation", "Share of tracked wealth", "Oldest valuation",
  ]);
  for (const [index, value] of [family.tiles.current_value, family.tiles.loans, family.tiles.net_value, family.tiles.annual_rent, family.tiles.invested].entries()) {
    expect(within(tiles[index]).getByTestId("re-dashboard-tile-value")).toHaveTextContent(formatCompactRupees(value));
  }
  expect(tiles[5]).toHaveTextContent(formatPercent(family.tiles.appreciation_pct));
  for (const id of ["re-dashboard-allocation", "re-dashboard-rented-yield", "re-dashboard-gross-net", "re-dashboard-filters", "re-dashboard-growth"]) {
    expect(screen.getByTestId(id)).toBeInTheDocument();
  }
  expect(screen.getByTestId("re-dashboard-allocation")).toHaveTextContent("gross value");
  const cards = screen.getAllByTestId("re-property-card");
  expect(cards).toHaveLength(family.properties.length);
  for (const [index, property] of family.properties.entries()) {
    const card = within(cards[index]);
    expect(card.getByText(property.name)).toBeInTheDocument();
    expect(card.getByTestId("re-property-value")).toHaveTextContent(formatCompactRupees(property.current_value));
    expect(card.getByTestId("gx-source-badge")).toHaveTextContent(copy.selfEstimated);
    expect(card.getByTestId("re-property-net-value")).toHaveTextContent(formatCompactRupees(property.net_value));
  }
  fireEvent.click(cards[0]);
  expect(onOpenProperty).toHaveBeenCalledWith(family.properties[0].id);
  fireEvent.click(screen.getByRole("button", { name: copy.add }));
  expect(onAddProperty).toHaveBeenCalledOnce();
  expect(screen.getByRole("button", { name: "Net of loans" })).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(screen.getByRole("button", { name: "Gross" }));
  expect(screen.getByRole("button", { name: "Gross" })).toHaveAttribute("aria-pressed", "true");
  expect(tiles[2]).toHaveTextContent(formatCompactRupees(family.tiles.net_value));
  expect(screen.getByText(copy.disclaimer)).toBeInTheDocument();
  view.unmount();
  const tileView = render(<RealEstateTiles tiles={family.tiles} />);
  const standaloneTiles = screen.getAllByTestId("re-dashboard-tile");
  expect(standaloneTiles).toHaveLength(8);
  expect(standaloneTiles[0].className).toContain("lg:row-span-2");
  expect(standaloneTiles[0].className).toContain("sm:col-span-2");
  expect(standaloneTiles[7].className).toContain("sm:col-span-2");
  expect(standaloneTiles[1].className).not.toContain("justify-between");
  expect(within(standaloneTiles[0]).getByTestId("re-dashboard-tile-label").className).toContain("uppercase");
  tileView.unmount();
  const onRetry = vi.fn();
  const stateView = render(<RealEstateDashboardPage data={null} growth={null} status="loading" onRetry={onRetry} onAddProperty={onAddProperty} onOpenProperty={onOpenProperty} />);
  expect(screen.getByTestId("re-dashboard-loading")).toBeInTheDocument();
  expect(screen.queryByTestId("re-dashboard-tile")).not.toBeInTheDocument();
  stateView.rerender(<RealEstateDashboardPage data={null} growth={null} status="error" onRetry={onRetry} onAddProperty={onAddProperty} onOpenProperty={onOpenProperty} />);
  expect(screen.getByTestId("re-dashboard-error")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(onRetry).toHaveBeenCalledOnce();
  stateView.rerender(<RealEstateDashboardPage data={{ ...family, tiles: { ...family.tiles, loans: null, net_value: null } }} growth={growth} onAddProperty={onAddProperty} onOpenProperty={onOpenProperty} />);
  for (const index of [1, 2]) {
    const value = within(screen.getAllByTestId("re-dashboard-tile")[index]).getByTestId("re-dashboard-tile-value");
    expect(value.textContent).toBe("–");
    expect(value).toHaveAttribute("title", expect.stringMatching(/\S/));
  }
});

it("empty state R2", () => {
  const onAddProperty = vi.fn();
  const view = render(<RealEstateEmptyState onAddProperty={onAddProperty} />);
  expect(view.container.firstElementChild?.className).toContain("border-dashed");
  expect(screen.getByText("Add your first property in 2 to 3 minutes")).toBeInTheDocument();
  for (const text of ["What you will need", "Do not have a value?", "Loans and rent"]) expect(screen.getByText(text)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: copy.add }));
  expect(onAddProperty).toHaveBeenCalledOnce();
  view.unmount();
  render(<RealEstateDashboardPage data={empty} growth={null} onAddProperty={onAddProperty} onOpenProperty={vi.fn()} />);
  expect(screen.getByText("Nothing added yet")).toBeInTheDocument();
  expect(screen.getByText("Add your first property in 2 to 3 minutes")).toBeInTheDocument();
  expect(screen.queryByTestId("re-property-card")).not.toBeInTheDocument();
  expect(screen.queryByTestId("re-dashboard-tile")).not.toBeInTheDocument();
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
  expect(screen.queryByText(/upload/i)).not.toBeInTheDocument();
});
