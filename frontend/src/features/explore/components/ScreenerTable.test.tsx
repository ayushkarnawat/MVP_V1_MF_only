import { fireEvent, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { paths } from "@/shell/nav/paths";
import { formatPercent } from "@/lib/format";
import { formatCrore } from "../exploreFormat";
import { exploreCopy, exploreScreenerPageCopy as copy } from "../exploreCopy";
import golden from "../fixtures/screener.json";
import ranked from "../fixtures/screener_ranked.json";
import type { ScreenerResult } from "../types";
import { ScreenerTable } from "./ScreenerTable";
import type { SortState } from "./SortableTable";

function setup(rows = golden.rows as ScreenerResult["rows"], showScore = false) {
  const onSort = vi.fn();
  const view = renderInShell(<ScreenerTable rows={rows} sort={{ key: "ret_3y", dir: "desc" }} onSort={onSort} showRisk={false} showScore={showScore} />);
  return { ...view, onSort };
}

it("keeps API order and formats returns cost and lakh sizes with the shared formatters", () => {
  setup();
  expect(screen.getByRole("table", { name: (n: string) => n === copy.resultsLabel })).toBeVisible();
  const rows = screen.getAllByTestId("ex-screen-row");
  expect(rows).toHaveLength(golden.rows.length);
  rows.forEach((row, i) => {
    const fund = golden.rows[i]; const cells = within(row).getAllByRole("cell");
    expect(within(row).getByRole("link", { name: (n: string) => n === fund.name })).toHaveAttribute("href", paths.explore.fund(fund.scheme_id));
    expect(row).toHaveTextContent(fund.amc_name);
    [fund.ret_1y, fund.ret_3y, fund.ret_5y].forEach((value, j) => expect(cells[j + 1]).toHaveTextContent(formatPercent(value, { digits: 1 })));
    expect(cells[4]).toHaveTextContent(formatPercent(fund.ter, { digits: 2 }));
    // Golden values are whole lakh: string shifting preserves decimal precision.
    const [whole, fraction = ""] = fund.aum.split("."); const digits = whole.padStart(3, "0");
    expect(cells[5]).toHaveTextContent(formatCrore(`${digits.slice(0, -2)}.${digits.slice(-2)}${fraction}`));
  });
});

it("shows a held badge only on a held row", () => {
  const rows = structuredClone(golden).rows; rows[0].held = true;
  setup(rows as ScreenerResult["rows"]);
  expect(within(screen.getAllByTestId("ex-screen-row")[0]).getByTestId("ex-held-badge")).toHaveTextContent(exploreCopy.heldBadge);
  expect(within(screen.getAllByTestId("ex-screen-row")[1]).queryByTestId("ex-held-badge")).toBeNull();
});

it("prints dashes rather than zeros for every missing figure", () => {
  const rows = structuredClone(golden).rows as ScreenerResult["rows"];
  Object.assign(rows[0], { ret_1y: null, ret_3y: null, ret_5y: null, ter: null, aum: null });
  setup(rows);
  expect(within(screen.getAllByTestId("ex-screen-row")[0]).getAllByRole("cell").slice(1).map(cell => cell.textContent)).toEqual(Array(5).fill("—"));
});

it("keeps Risk absent pending X3-2b and shows Score only when requested", () => {
  const view = setup();
  expect(screen.queryByTestId("ex-screen-col-risk")).toBeNull();
  expect(screen.queryByTestId("ex-screen-col-score")).toBeNull();
  expect(screen.queryByTestId("ex-score-chip")).toBeNull();
  view.unmount(); setup(ranked.rows as ScreenerResult["rows"], true);
  expect(screen.queryByTestId("ex-screen-col-risk")).toBeNull();
  expect(screen.getByTestId("ex-screen-col-score")).toHaveTextContent(copy.colScore);
  expect(screen.getAllByTestId("ex-score-chip")).toHaveLength(2);
});

it("uses the first direction for each sortable header and flips an active header", () => {
  const view = setup();
  const columns = [[copy.colFund, "name", "asc"], [copy.col1y, "ret_1y", "desc"], [copy.col5y, "ret_5y", "desc"], [copy.colCost, "cost", "asc"], [copy.colSize, "size", "desc"]] as const;
  for (const [label, key, dir] of columns) {
    fireEvent.click(screen.getByRole("button", { name: (n: string) => n === label }));
    expect(view.onSort).toHaveBeenLastCalledWith({ key, dir });
  }
  const header = screen.getByRole("button", { name: (n: string) => n === copy.col3y });
  expect(header.closest("th")).toHaveAttribute("aria-sort", "descending");
  fireEvent.click(header); expect(view.onSort).toHaveBeenLastCalledWith({ key: "ret_3y", dir: "asc" });
  const sort: SortState = { key: "ret_3y", dir: "asc" };
  view.rerender(<ScreenerTable rows={golden.rows as ScreenerResult["rows"]} sort={sort} onSort={view.onSort} showRisk={false} showScore={false} />);
  expect(screen.getByRole("button", { name: (n: string) => n === copy.col3y }).closest("th")).toHaveAttribute("aria-sort", "ascending");
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.col3y }));
  expect(view.onSort).toHaveBeenLastCalledWith({ key: "ret_3y", dir: "desc" });
});
