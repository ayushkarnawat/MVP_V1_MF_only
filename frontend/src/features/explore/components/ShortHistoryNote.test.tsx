import { cleanup, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { exploreCopy as copy } from "../exploreCopy";
import categoryFunds from "../fixtures/category_funds_flexi.json";
import compare from "../fixtures/compare.json";
import overview from "../fixtures/overview.json";
import screenerGolden from "../fixtures/screener.json";
import { categoryFundsSchema, compareSchema, overviewSchema, type CompareResult, type HistoryStatus, type ListFundRow, type ScreenerResult } from "../types";
import { CompareTable } from "./CompareTable";
import { RankedFundTable } from "./RankedFundTable";
import { ScreenerTable } from "./ScreenerTable";
import { ShortHistoryNote, isShortHistory, shortHistoryText } from "./ShortHistoryNote";

afterEach(cleanup);
const SHORT: HistoryStatus = { sufficient: false, nav_days: 42, since: "2026-10-01" };
const LINE = "This fund has only 42 days of price history, so long-period returns and risk numbers are not shown yet.";

it("says the owner's sentence with the number of priced days", () => {
  expect(shortHistoryText(SHORT)).toBe(LINE);
  expect(shortHistoryText({ ...SHORT, nav_days: 1 })).toBe(copy.states.shortHistoryOne);
  expect(shortHistoryText({ ...SHORT, nav_days: 0, since: null })).toBe(copy.states.shortHistoryNone);
});

it("draws nothing for a fund with enough history or no status", () => {
  for (const status of [undefined, null, { sufficient: true, nav_days: 900, since: "2020-01-01" }]) {
    expect(isShortHistory(status)).toBe(false);
    const { container, unmount } = render(<ShortHistoryNote status={status} />);
    expect(container).toBeEmptyDOMElement();
    unmount();
  }
});

it("draws one calm line as a note on the page and as a caption in a row", () => {
  render(<ShortHistoryNote status={SHORT} />);
  expect(screen.getByRole("note")).toHaveTextContent(LINE);
  cleanup();
  render(<ShortHistoryNote status={SHORT} variant="row" testId="row-note" />);
  expect(screen.getByTestId("row-note")).toHaveTextContent(LINE);
  expect(screen.queryByRole("note")).toBeNull();
});

it("accepts the additive field in the overview and list contracts, and rejects a malformed one", () => {
  expect(overviewSchema.check({ ...overview, history_status: SHORT }, "$")).toEqual([]);
  expect(overviewSchema.check({ ...overview, history_status: undefined }, "$")).toEqual([]);
  expect(overviewSchema.check({ ...overview, history_status: { sufficient: "no", nav_days: -1, since: "x" } }, "$").length).toBeGreaterThan(0);
  const rows = structuredClone(categoryFunds.rows) as ListFundRow[];
  rows[0].history_status = SHORT;
  expect(categoryFundsSchema.check({ ...categoryFunds, rows }, "$")).toEqual([]);
  expect(categoryFundsSchema.check({ ...categoryFunds, rows: [{ ...rows[0], history_status: { nav_days: 3 } }] }, "$").length).toBeGreaterThan(0);
});

it("labels a short-history row in a category list, unranked, without a young-fund chip", () => {
  const rows = structuredClone(categoryFunds.rows) as ListFundRow[];
  Object.assign(rows[1], { history_status: SHORT, rank: null, score: null, ret_1y: null, ret_3y: null, ret_5y: null,
    data_flags: ["insufficient_history"] });
  render(<MemoryRouter><RankedFundTable rows={rows} total={rows.length} sort={{ key: "rank", dir: "asc" }} onSort={vi.fn()}
    rankVisible scoreVisible={false} idPrefix="ex-cat" /></MemoryRouter>);
  const all = screen.getAllByTestId("ex-cat-row");
  expect(within(all[1]).getByTestId("ex-cat-short-history")).toHaveTextContent(LINE);
  expect(within(all[1]).queryByTestId("ex-cat-chip-young")).toBeNull();
  expect(within(all[1]).getByLabelText(copy.score.notRanked)).toBeInTheDocument();
  expect(screen.getAllByTestId("ex-cat-short-history")).toHaveLength(1);
});

it("labels a short-history row in the screener and in compare", () => {
  const rows = structuredClone(screenerGolden.rows) as ScreenerResult["rows"];
  rows[0].history_status = SHORT;
  renderInShell(<ScreenerTable rows={rows} sort={{ key: "ret_3y", dir: "desc" }} onSort={vi.fn()} showRisk={false} showScore={false} />);
  expect(within(screen.getAllByTestId("ex-screen-row")[0]).getByTestId("ex-screen-short-history")).toHaveTextContent(LINE);
  cleanup();
  const data = structuredClone(compare) as CompareResult;
  data.rows[1].history_status = SHORT;
  expect(compareSchema.check(data, "$")).toEqual([]);
  renderInShell(<CompareTable data={data} categoryNames={{}} onRemove={vi.fn()} />);
  expect(screen.getAllByTestId("ex-compare-short-history")).toHaveLength(1);
  expect(screen.getByTestId("ex-compare-short-history")).toHaveTextContent(LINE);
});
