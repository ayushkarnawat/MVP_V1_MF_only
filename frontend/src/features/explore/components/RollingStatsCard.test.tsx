import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { ApiError } from "@/lib/apiClient";
import { formatDate, formatPercent } from "@/lib/format";
import type { Schema } from "../../individual-fund/fixtures/schema";
import * as api from "../api";
import { explorePerformanceCopy as copy } from "../exploreCopy";
import { formatPoints } from "../exploreFormat";
import { rollingStatsSchema, rollingStatsReadySchema } from "../types";
import type { RollingStats, TenYearReady } from "../types";
import golden from "../fixtures/rolling_stats.json";
import { RollingStatsCard } from "./RollingStatsCard";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
const rolling = checked(rollingStatsReadySchema, checked(rollingStatsSchema, golden));
const ID = rolling.scheme_id;
afterEach(() => vi.restoreAllMocks());
function variant(patch: (value: RollingStats) => void) { const value = structuredClone(rolling); patch(value); return checked(rollingStatsSchema, value); }
function mount(value: ReturnType<typeof variant> = rolling) {
  const spy = vi.spyOn(api, "getRollingStats").mockResolvedValue(value);
  return { ...renderInShell(<RollingStatsCard schemeId={ID} />), spy };
}
function tile(key: string) { const item = screen.getAllByTestId("ex-perf-tile").find(item => item.dataset.key === key); if (!item) throw new Error(key); return within(item); }
async function ready() { return screen.findByTestId("ex-perf-rolling"); }
const tenYear: TenYearReady = { status: "ready", start_date: "2016-12-31", end_date: "2026-12-31", fund_pct: "15.6000", benchmark_pct: "13.4000", difference_pts: "2.2000", benchmark_reason: null };

it("requests the server default window and forwards an abort signal", async () => {
  const { spy } = mount(); await ready(); expect(spy.mock.calls[0]).toEqual([ID, undefined, expect.any(AbortSignal)]);
});
it("shows the payload window with all five window buttons in order", async () => {
  mount(); await ready(); expect(screen.getByRole("heading", { name: (n: string) => n === fill(copy.rollingTitle, { window: copy.windowLabels[36] }) })).toBeInTheDocument();
  const buttons = within(screen.getByTestId("ex-perf-window")).getAllByRole("button");
  expect(buttons.map(button => button.textContent)).toEqual([12, 36, 60, 84, 120].map(window => copy.windowLabels[window as keyof typeof copy.windowLabels]));
  buttons.forEach((button, index) => expect(button).toHaveAttribute("aria-pressed", String(index === 1)));
});
it("shows seven labelled tiles in order and the dated period", async () => {
  mount(); await ready(); const keys = ["average", "best", "worst", "share_positive", "median", "share_beating_benchmark", "category_median"] as const;
  expect(screen.getAllByTestId("ex-perf-tile").map(item => item.dataset.key)).toEqual(keys);
  const data = rolling.rolling; if (data.status !== "ready") throw new Error("ready rolling fixture required");
  for (const key of keys) {
    expect(tile(key).getByText(copy.tileLabels[key])).toBeInTheDocument();
    const share = key === "share_positive" || key === "share_beating_benchmark";
    expect(tile(key).getByTestId("ex-perf-tile-value").textContent).toBe(formatPercent(data[key], { digits: share ? 0 : 1 }));
    if (share) expect(tile(key).getByText(copy.ofPeriods)).toBeInTheDocument();
  }
  expect(screen.getByTestId("ex-perf-period").textContent).toBe(fill(copy.period, { first: formatDate(data.first_window_end), last: formatDate(data.last_window_end), n: 13 }));
});
it("names the benchmark used for comparison", async () => {
  mount(); await ready(); expect(screen.getByTestId("ex-perf-benchmark").textContent).toBe(fill(copy.benchmarkLine, { label: "Nifty 500" }));
});
it("explains every unavailable benchmark and keeps its share as a dash", async () => {
  for (const reason of ["no_category_benchmark", "benchmark_history_short", "benchmark_stale"] as const) {
    const view = mount(variant(value => { if (value.rolling.status !== "ready") throw new Error("ready"); value.rolling.benchmark = { status: "unavailable", key: null, label: null, reason }; value.rolling.share_beating_benchmark = null; }));
    await ready(); expect(tile("share_beating_benchmark").getByTestId("ex-perf-tile-value").textContent).toBe("—");
    expect(screen.getByTestId("ex-perf-benchmark").textContent).toBe(copy.benchmarkReasons[reason]); view.unmount(); vi.restoreAllMocks();
  }
});
it("keeps the category median tile with its missing reason", async () => {
  mount(); await ready(); expect(tile("category_median").getByTestId("ex-perf-tile-value").textContent).toBe("—"); expect(tile("category_median").getByText(copy.categoryMedianMissing)).toBeInTheDocument();
});
it("requests a selected window and presses it after the response", async () => {
  const { spy } = mount(); await ready();
  spy.mockResolvedValueOnce(variant(value => { if (value.rolling.status !== "ready") throw new Error("ready"); value.rolling.window_months = 60; }));
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.windowLabels[60] }));
  await waitFor(() => expect(spy.mock.calls[1]).toEqual([ID, 60, expect.any(AbortSignal)]));
  await waitFor(() => expect(screen.getByRole("button", { name: (n: string) => n === copy.windowLabels[60] })).toHaveAttribute("aria-pressed", "true"));
});
it("explains short history and keeps the window controls", async () => {
  mount(variant(value => { value.rolling = { status: "unavailable", reason: "history_too_short", months_needed: 60, months_held: 40 }; }));
  expect((await screen.findByTestId("ex-perf-rolling-unavailable")).textContent).toBe(fill(copy.historyShort, { needed: 60, held: 40 }));
  expect(screen.queryByTestId("ex-perf-tile")).not.toBeInTheDocument(); expect(within(screen.getByTestId("ex-perf-window")).getAllByRole("button")).toHaveLength(5);
});
it("explains stale prices without showing tiles or the range", async () => {
  mount(checked(rollingStatsSchema, { status: "unavailable", reason: "prices_stale" }));
  expect((await screen.findByTestId("ex-perf-unavailable")).textContent).toBe(copy.unavailable.prices_stale);
  expect(screen.queryByTestId("ex-perf-tile")).not.toBeInTheDocument(); expect(screen.queryByTestId("ex-perf-nav-range")).not.toBeInTheDocument();
});
it("explains every other unavailable price history reason", async () => {
  for (const reason of ["no_prices", "price_data_invalid", "no_prices_in_52_weeks"] as const) {
    const view = mount(checked(rollingStatsSchema, { status: "unavailable", reason }));
    expect((await screen.findByTestId("ex-perf-unavailable")).textContent).toBe(copy.unavailable[reason]);
    expect(screen.queryByTestId("ex-perf-tile")).not.toBeInTheDocument(); expect(screen.queryByTestId("ex-perf-nav-range")).not.toBeInTheDocument(); view.unmount(); vi.restoreAllMocks();
  }
});
it("dates the reason for a missing ten-year return", async () => {
  mount(); expect((await screen.findByTestId("ex-perf-ten-year-unavailable")).textContent).toBe(fill(copy.tenYearShort, { date: formatDate("2022-12-31") }));
});
it("shows a ten-year fund return, benchmark and signed difference", async () => {
  mount(variant(value => { value.ten_year = structuredClone(tenYear); })); const block = within(await screen.findByTestId("ex-perf-ten-year"));
  for (const text of [copy.tenYearTitle, copy.thisFund, copy.benchmark, copy.difference, formatPercent(tenYear.fund_pct, { digits: 1 }), formatPercent(tenYear.benchmark_pct, { digits: 1 }), formatPoints(tenYear.difference_pts, { digits: 1 }), fill(copy.tenYearPeriod, { start: formatDate(tenYear.start_date), end: formatDate(tenYear.end_date) })]) expect(block.getByText(text)).toBeInTheDocument();
});
it("keeps missing ten-year benchmark and difference as dashes", async () => {
  mount(variant(value => { value.ten_year = { ...structuredClone(tenYear), benchmark_pct: null, difference_pts: null, benchmark_reason: "no_category_benchmark" }; }));
  const block = within(await screen.findByTestId("ex-perf-ten-year")); expect(block.getAllByText("—")).toHaveLength(2); expect(block.getByText(copy.benchmarkReasons.no_category_benchmark)).toBeInTheDocument();
});
it("leaves the deferred growth chart and returns table absent", async () => {
  mount(); await ready(); for (const text of ["Growth of ₹10,000", "Since launch", "Category avg"]) expect(screen.queryByText(text)).not.toBeInTheDocument(); expect(screen.queryByTestId("ex-perf-returns")).not.toBeInTheDocument();
});
it("keeps loading and failure local, retries, and refetches a new scheme without scores", async () => {
  const spy = vi.spyOn(api, "getRollingStats").mockImplementation(() => new Promise(() => {}));
  const view = renderInShell(<><RollingStatsCard schemeId={ID} /><p data-testid="sibling">Sibling</p></>);
  expect(await screen.findByTestId("ex-perf-loading")).toBeInTheDocument(); expect(screen.getByTestId("sibling")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-perf-tile")).not.toBeInTheDocument(); expect(view.container.querySelector("figure")).toBeNull(); view.unmount();
  spy.mockRejectedValue(new ApiError(500, "x"));
  const failed = renderInShell(<><RollingStatsCard schemeId={ID} /><p data-testid="sibling">Sibling</p></>);
  const error = await screen.findByTestId("ex-perf-error"); expect(screen.getByTestId("sibling")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-perf-tile")).not.toBeInTheDocument(); expect(failed.container.querySelector("figure")).toBeNull();
  const calls = spy.mock.calls.length; spy.mockResolvedValue(rolling);
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" })); await ready(); expect(spy).toHaveBeenCalledTimes(calls + 1);
  const next = "00000000-0000-0000-0000-0000000004d2";
  failed.rerender(<><RollingStatsCard schemeId={next} /><p data-testid="sibling">Sibling</p></>);
  await waitFor(() => expect(spy).toHaveBeenLastCalledWith(next, undefined, expect.any(AbortSignal))); await ready();
  expect(screen.getByTestId("ex-perf-rolling").textContent).not.toMatch(/\b(rank|score)\b/i); expect(failed.container.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  for (const item of failed.container.querySelectorAll("[data-tone]")) expect(item.textContent).toMatch(/[+−\-▲▼=≠]/);
});
