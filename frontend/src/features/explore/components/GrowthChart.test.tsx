import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { ApiError } from "@/lib/apiClient";
import { formatDate, formatRupees } from "@/lib/format";
import type { Schema } from "../../individual-fund/fixtures/schema";
import * as api from "../api";
import { exploreGrowthReturnsCopy as copy, explorePerformanceCopy as performance } from "../exploreCopy";
import { growthSchema, growthReadySchema } from "../types";
import type { GrowthPeriod, GrowthReady, PerfUnavailable } from "../types";
import golden from "../fixtures/growth.json";
import { GrowthChart } from "./GrowthChart";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
const growth = checked(growthReadySchema, checked(growthSchema, golden));
const ID = growth.scheme_id;
const PERIODS: GrowthPeriod[] = ["1M", "3M", "6M", "1Y", "3Y", "5Y", "10Y", "max"];
afterEach(() => vi.restoreAllMocks());
function variant(patch: (value: GrowthReady) => void) { const value = structuredClone(growth); patch(value); return checked(growthSchema, value); }
function mount(value: GrowthReady | PerfUnavailable = growth) {
  const spy = vi.spyOn(api, "getFundGrowth").mockResolvedValue(value);
  return { ...renderInShell(<GrowthChart schemeId={ID} />), spy };
}
async function ready() { await screen.findByTestId("ex-perf-growth-figure"); return screen.getByTestId("ex-perf-growth"); }
function caption(value: GrowthReady, benchmark = true) {
  const last = value.points[value.points.length - 1];
  return fill(benchmark ? copy.growthCaption : copy.growthCaptionNoBenchmark, { start: formatDate(value.start_date), end: formatDate(value.end_date), fund: formatRupees(last.fund), benchmark: formatRupees(last.benchmark) });
}
it("requests the server default period with cancellation", async () => {
  const { spy } = mount(); await ready(); expect(spy.mock.calls[0]).toEqual([ID, undefined, expect.any(AbortSignal)]);
});
it("shows the heading and all eight periods in order with the payload period pressed", async () => {
  mount(); await ready(); expect(screen.getByRole("heading", { name: (n: string) => n === copy.growthTitle })).toBeInTheDocument();
  expect(screen.getByText(copy.growthSub)).toBeInTheDocument();
  const group = screen.getByTestId("ex-perf-growth-period"); expect(group).toHaveAttribute("role", "group");
  const buttons = within(group).getAllByRole("button"); expect(buttons).toHaveLength(8);
  PERIODS.forEach((period, i) => { expect(buttons[i]).toHaveAccessibleName(copy.periodLabels[period]); expect(buttons[i]).toHaveAttribute("aria-pressed", String(period === growth.period)); });
});
it("provides the named image, plain caption and series point counts", async () => {
  mount(); await ready(); const figure = screen.getByTestId("ex-perf-growth-figure"); expect(figure.tagName).toBe("FIGURE");
  expect(within(figure).getAllByRole("img")).toHaveLength(1);
  expect(within(figure).getByRole("img", { name: (n: string) => n === copy.growthChartName })).toBeInTheDocument();
  expect(figure.querySelector("figcaption")?.textContent).toBe(caption(growth));
  const series = within(figure).getAllByTestId("ex-perf-growth-series"); expect(series).toHaveLength(2);
  for (const key of ["fund", "benchmark"] as const) {
    const line = series.find(item => item.dataset.series === key); expect(line).toBeDefined();
    expect(line).toHaveAttribute("data-points", String(growth.points.filter(point => point[key] !== null).length));
  }
});
it("keeps all legend labels and the unavailable category explanation", async () => {
  mount(); await ready(); const legend = within(screen.getByTestId("ex-perf-growth-legend"));
  for (const label of [copy.legendFund, copy.legendBenchmark, copy.legendCategory]) expect(legend.getByText(label)).toBeInTheDocument();
  expect(legend.getByTestId("ex-perf-growth-category")).toHaveTextContent(performance.categoryMedianMissing);
});
it("requests and presses a changed period after the answer", async () => {
  const { spy } = mount(); await ready(); spy.mockResolvedValueOnce(variant(value => { value.period = "5Y"; }));
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.periodLabels["5Y"] }));
  await waitFor(() => expect(spy.mock.calls[1]).toEqual([ID, "5Y", expect.any(AbortSignal)]));
  await waitFor(() => expect(screen.getByRole("button", { name: (n: string) => n === copy.periodLabels["5Y"] })).toHaveAttribute("aria-pressed", "true"));
});
it("explains a clamped start and omits the note otherwise", async () => {
  const view = mount(); await ready(); expect(screen.queryByTestId("ex-perf-growth-clamped")).not.toBeInTheDocument(); view.unmount(); vi.restoreAllMocks();
  mount(variant(value => { value.clamped = true; })); await ready();
  expect(screen.getByTestId("ex-perf-growth-clamped").textContent).toBe(fill(copy.growthClamped, { date: formatDate(growth.start_date) }));
});
it("keeps only the fund series and its caption for each unavailable benchmark", async () => {
  for (const reason of ["no_category_benchmark", "benchmark_history_short"] as const) {
    const data = checked(growthReadySchema, variant(value => { value.benchmark = { status: "unavailable", key: null, label: null, reason }; value.points.forEach(point => { point.benchmark = null; }); }));
    const view = mount(data); await ready(); const figure = screen.getByTestId("ex-perf-growth-figure");
    const series = within(figure).getAllByTestId("ex-perf-growth-series"); expect(series).toHaveLength(1); expect(series[0]).toHaveAttribute("data-series", "fund");
    expect(figure.querySelector("figcaption")?.textContent).toBe(caption(data, false));
    expect(screen.getByTestId("ex-perf-growth-benchmark-note").textContent).toBe(performance.benchmarkReasons[reason]); view.unmount(); vi.restoreAllMocks();
  }
});
it("explains each unavailable price state while keeping the period controls", async () => {
  for (const reason of ["no_prices", "price_data_invalid"] as const) {
    const view = mount(checked(growthSchema, { status: "unavailable", reason }));
    expect((await screen.findByTestId("ex-perf-growth-unavailable")).textContent).toBe(performance.unavailable[reason]);
    expect(screen.queryByTestId("ex-perf-growth-figure")).not.toBeInTheDocument();
    expect(within(screen.getByTestId("ex-perf-growth-period")).getAllByRole("button")).toHaveLength(8); view.unmount(); vi.restoreAllMocks();
  }
});
it("handles an unknown unavailable reason without throwing", async () => {
  mount({ status: "unavailable", reason: "not_computed_yet" } as unknown as PerfUnavailable);
  expect((await screen.findByTestId("ex-perf-growth-unavailable")).textContent).toBe(performance.categoryMedianMissing);
});
it("loads independently and leaves a sibling visible", async () => {
  vi.spyOn(api, "getFundGrowth").mockReturnValue(new Promise(() => {}));
  renderInShell(<><GrowthChart schemeId={ID} /><p data-testid="sibling">Sibling</p></>);
  expect(await screen.findByTestId("ex-perf-growth-loading")).toBeInTheDocument(); expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(screen.queryByTestId("ex-perf-growth-figure")).not.toBeInTheDocument();
});
it("fails independently and retries without removing its sibling", async () => {
  const spy = vi.spyOn(api, "getFundGrowth").mockRejectedValue(new ApiError(500, "x"));
  renderInShell(<><GrowthChart schemeId={ID} /><p data-testid="sibling">Sibling</p></>);
  const error = await screen.findByTestId("ex-perf-growth-error"); expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(screen.queryByTestId("ex-perf-growth-figure")).not.toBeInTheDocument();
  spy.mockResolvedValue(growth); fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" })); await ready();
  expect(spy.mock.calls[1]).toEqual([ID, undefined, expect.any(AbortSignal)]);
});
it("fetches a new scheme id", async () => {
  const { spy, rerender } = mount(); await ready(); rerender(<GrowthChart schemeId="new-id" />);
  await waitFor(() => expect(spy).toHaveBeenLastCalledWith("new-id", undefined, expect.any(AbortSignal)));
});
it("shows no score or rank", async () => {
  mount(); const root = await ready(); expect(root.textContent).not.toMatch(/\b(rank|score)\b/i); expect(root.querySelector('[data-testid^="ex-score-"]')).toBeNull();
});
it("makes no forecast", async () => {
  mount(); expect((await ready()).textContent).not.toMatch(/\b(will|guarantee\w*|expected|forecast)\b/i);
});
