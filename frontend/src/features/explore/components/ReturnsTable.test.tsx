import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { ApiError } from "@/lib/apiClient";
import { formatDate, formatPercent } from "@/lib/format";
import type { Schema } from "../../individual-fund/fixtures/schema";
import * as api from "../api";
import { exploreCopy, exploreGrowthReturnsCopy as copy, explorePerformanceCopy as performance, exploreExpensesCopy as expenses } from "../exploreCopy";
import { formatPoints } from "../exploreFormat";
import { returnsSchema, returnsReadySchema } from "../types";
import type { ReturnsTable as ReturnsTableData, PerfUnavailable } from "../types";
import golden from "../fixtures/returns.json";
import { ReturnsTable } from "./ReturnsTable";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
const returns = checked(returnsReadySchema, checked(returnsSchema, golden));
const ID = returns.scheme_id;
const ROWS = ["fund", "benchmark", "category", "difference"] as const;
afterEach(() => vi.restoreAllMocks());
function variant(patch: (value: ReturnsTableData) => void) { const value = structuredClone(returns); patch(value); return checked(returnsSchema, value); }
function mount(value: ReturnsTableData | PerfUnavailable = returns) {
  const spy = vi.spyOn(api, "getFundReturns").mockResolvedValue(value);
  return { ...renderInShell(<ReturnsTable schemeId={ID} />), spy };
}
async function ready() { await screen.findByRole("table", { name: (n: string) => n === copy.returnsTitle }); return screen.getByTestId("ex-perf-returns"); }
function row(key: typeof ROWS[number]) {
  const element = screen.getAllByTestId("ex-perf-returns-row").find(item => item.dataset.key === key);
  if (!element) throw new Error(key); return within(element);
}
function cells(key: typeof ROWS[number]) { return row(key).getAllByTestId("ex-perf-returns-cell"); }
it("requests returns with cancellation", async () => {
  const { spy } = mount(); await ready(); expect(spy.mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]);
});
it("names the table and shows the plan, end date and seven columns in order", async () => {
  mount(); await ready(); expect(screen.getByRole("heading", { name: (n: string) => n === copy.returnsTitle })).toBeInTheDocument();
  expect(screen.getByText(fill(copy.returnsSub, { plan: exploreCopy.variant.direct, date: formatDate(returns.end_date) }))).toBeInTheDocument();
  const table = screen.getByRole("table", { name: (n: string) => n === copy.returnsTitle });
  // A leading blank corner header is allowed; the seven period headers retain their order.
  const headers = within(table).getAllByRole("columnheader").filter(item => item.textContent?.trim());
  expect(headers.map(item => item.textContent)).toEqual(returns.periods.map(period => copy.columnLabels[period.key]));
});
it("keeps all four row headers and seven cells per row in payload order", async () => {
  mount(); await ready(); expect(screen.getAllByTestId("ex-perf-returns-row").map(item => item.dataset.key)).toEqual(ROWS);
  for (const key of ROWS) {
    expect(row(key).getByRole("rowheader", { name: (n: string) => n === copy.rowLabels[key] })).toBeInTheDocument();
    expect(cells(key).map(item => item.dataset.key)).toEqual(returns.periods.map(period => period.key));
    expect(row(key).getAllByRole("cell")).toHaveLength(7);
  }
});
it("formats each percentage and point difference and keeps nulls as dashes", async () => {
  mount(); await ready(); const fields = { fund: "fund_pct", benchmark: "benchmark_pct", category: "category_pct", difference: "difference_pts" } as const;
  for (const key of ROWS) cells(key).forEach((cell, i) => {
    const value = returns.periods[i][fields[key]];
    expect(cell.textContent).toBe(key === "difference" ? formatPoints(value, { digits: 1 }) : formatPercent(value, { digits: 1 }));
    if (value === null) expect(cell.textContent).toBe("—");
  });
});
it("explains absolute and annualised returns", async () => {
  mount(); await ready(); expect(screen.getByTestId("ex-perf-returns-note").textContent).toBe(copy.returnsNote);
});
it("dates the category average and names its pool size", async () => {
  mount(); await ready(); if (returns.category_pool_size === null) throw new Error("pool required");
  expect(screen.getByTestId("ex-perf-returns-category-note").textContent).toBe(fill(copy.categoryAsOf, { peers: returns.category_pool_size, date: formatDate(returns.category_as_of) }));
});
it("explains each unavailable category and keeps all its cells as dashes", async () => {
  for (const reason of ["metrics_not_ready", "pool_under_minimum"] as const) {
    const view = mount(variant(value => { value.category_reason = reason; value.category_pool_size = reason === "metrics_not_ready" ? null : 1; value.category_as_of = null; value.periods.forEach(period => { period.category_pct = null; }); }));
    await ready(); expect(cells("category").map(cell => cell.textContent)).toEqual(Array(7).fill("—"));
    expect(screen.getByTestId("ex-perf-returns-category-note").textContent).toBe(expenses.categoryReasons[reason]); view.unmount(); vi.restoreAllMocks();
  }
});
it("explains each unavailable benchmark and keeps benchmark and difference as dashes", async () => {
  for (const reason of ["no_category_benchmark", "benchmark_history_short", "benchmark_stale"] as const) {
    const view = mount(variant(value => { value.benchmark = { status: "unavailable", key: null, label: null, reason }; value.periods.forEach(period => { period.benchmark_pct = null; period.difference_pts = null; }); }));
    await ready(); for (const key of ["benchmark", "difference"] as const) expect(cells(key).map(cell => cell.textContent)).toEqual(Array(7).fill("—"));
    expect(screen.getByTestId("ex-perf-returns-benchmark-note").textContent).toBe(performance.benchmarkReasons[reason]); view.unmount(); vi.restoreAllMocks();
  }
});
it("shows dashes in every row for the long periods of a young fund", async () => {
  mount(variant(value => { value.periods.slice(3, 6).forEach(period => { period.start_date = null; period.fund_pct = null; period.benchmark_pct = null; period.category_pct = null; period.difference_pts = null; }); }));
  await ready(); for (const key of ROWS) for (const cell of cells(key).slice(3, 6)) expect(cell.textContent).toBe("—");
});
it("uses the dated subline when the plan is unknown", async () => {
  mount(variant(value => { value.plan = null; })); await ready();
  expect(screen.getByText(fill(copy.returnsSubNoPlan, { date: formatDate(returns.end_date) }))).toBeInTheDocument();
});
it("explains unavailable prices and falls back safely for an unknown reason", async () => {
  for (const reason of ["no_prices", "price_data_invalid", "not_computed_yet"] as const) {
    const data = reason === "not_computed_yet" ? { status: "unavailable", reason } as unknown as PerfUnavailable : checked(returnsSchema, { status: "unavailable", reason });
    const view = mount(data);
    expect((await screen.findByTestId("ex-perf-returns-unavailable")).textContent).toBe(reason === "not_computed_yet" ? performance.categoryMedianMissing : performance.unavailable[reason]);
    expect(screen.queryByRole("table")).not.toBeInTheDocument(); view.unmount(); vi.restoreAllMocks();
  }
});
it("never uses colour alone for signed figures", async () => {
  for (const data of [returns, variant(value => { value.periods[2].difference_pts = "-3.1000"; })]) {
    const view = mount(data); const root = await ready();
    for (const element of root.querySelectorAll("[data-tone]")) expect(element.textContent).toMatch(/[+\-=]/);
    expect(cells("difference")[2].textContent).toBe(formatPoints(checked(returnsReadySchema, data).periods[2].difference_pts, { digits: 1 }));
    view.unmount(); vi.restoreAllMocks();
  }
});
it("loads independently while a sibling remains visible", async () => {
  vi.spyOn(api, "getFundReturns").mockReturnValue(new Promise(() => {}));
  renderInShell(<><ReturnsTable schemeId={ID} /><p data-testid="sibling">Sibling</p></>);
  expect(await screen.findByTestId("ex-perf-returns-loading")).toBeInTheDocument(); expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(screen.queryByRole("table")).not.toBeInTheDocument();
});
it("fails independently and retries while a sibling remains visible", async () => {
  const spy = vi.spyOn(api, "getFundReturns").mockRejectedValue(new ApiError(500, "x"));
  renderInShell(<><ReturnsTable schemeId={ID} /><p data-testid="sibling">Sibling</p></>);
  const error = await screen.findByTestId("ex-perf-returns-error"); expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(screen.queryByRole("table")).not.toBeInTheDocument();
  spy.mockResolvedValue(returns); fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" })); await ready();
  expect(spy.mock.calls[1]).toEqual([ID, expect.any(AbortSignal)]);
});
it("fetches when the scheme id changes", async () => {
  const { spy, rerender } = mount(); await ready(); rerender(<ReturnsTable schemeId="new-id" />);
  await waitFor(() => expect(spy).toHaveBeenLastCalledWith("new-id", expect.any(AbortSignal)));
});
it("shows no score or rank", async () => {
  mount(); const root = await ready(); expect(root.textContent).not.toMatch(/\b(rank|score)\b/i); expect(root.querySelector('[data-testid^="ex-score-"]')).toBeNull();
});
it("keeps the labelled heading in loading, error and unavailable states", async () => {
  vi.spyOn(api, "getFundReturns").mockReturnValue(new Promise(() => {}));
  const loading = renderInShell(<ReturnsTable schemeId={ID} />);
  const section = await screen.findByTestId("ex-perf-returns");
  expect(within(section).getByRole("heading", { name: (n: string) => n === copy.returnsTitle })).toBeInTheDocument();
  expect(section.getAttribute("aria-labelledby")).toBe(within(section).getByRole("heading", { name: (n: string) => n === copy.returnsTitle }).id);
  loading.unmount();
  vi.restoreAllMocks();
  vi.spyOn(api, "getFundReturns").mockRejectedValue(new ApiError(500, "x"));
  renderInShell(<ReturnsTable schemeId={ID} />);
  await screen.findByTestId("ex-perf-returns-error");
  expect(screen.getByRole("heading", { name: (n: string) => n === copy.returnsTitle })).toBeInTheDocument();
});
