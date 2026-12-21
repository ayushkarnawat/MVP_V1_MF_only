import { performance } from "node:perf_hooks";
import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { replay } from "../calc/replay";
import { getCalcSeries } from "../api";
import { invalidateApiCache } from "@/lib/apiClient";
import { formatRupees } from "../exploreFormat";
import { formatSignedRupees, formatXirr } from "@/features/individual-fund/fundFormat";
import { exploreCopy as copy } from "../exploreCopy";
import type { CalcInput } from "../types";
import rawSeries from "../fixtures/calc_series.json";
import type { CalcSeriesResult } from "../types";
import golden from "../calc/replay.golden.json";
import { CalculatorCard } from "./CalculatorCard";

const series = rawSeries as unknown as CalcSeriesResult;

const monthly = golden[0];
function answers(expected: typeof monthly.expected) {
  expect(screen.getByTestId("ex-calc-result-invested")).toHaveTextContent(formatRupees(expected.invested));
  expect(screen.getByTestId("ex-calc-result-value")).toHaveTextContent(formatRupees(expected.value));
  expect(screen.getByTestId("ex-calc-result-gain")).toHaveTextContent(formatSignedRupees(expected.gain));
  expect(screen.getByTestId("ex-calc-result-return")).toHaveTextContent(formatXirr(expected.xirrOrCagr));
}
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); vi.restoreAllMocks(); invalidateApiCache(); });

it("starts with a monthly five thousand SIP since launch and shows all four answers", () => {
  render(<CalculatorCard series={series} />);
  expect(screen.getByTestId("ex-calc-card")).toBeInTheDocument();
  expect(screen.getByTestId("ex-calc-mode")).toBeInTheDocument();
  expect(screen.getByTestId("ex-calc-period")).toBeInTheDocument();
  expect(screen.getByTestId("ex-calc-amount")).toHaveTextContent(formatRupees("5000"));
  expect(screen.getByRole("slider", { name: copy.calculator.sliderAmount })).toHaveValue("5000");
  expect(screen.getByRole("button", { name: copy.calculator.sip })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByTestId("ex-calc-result-invested")).toHaveTextContent(formatRupees("15000"));
  expect(screen.getByTestId("ex-calc-result-value")).toHaveTextContent(formatRupees("18750"));
  expect(screen.getByTestId("ex-calc-result-gain")).toHaveTextContent(formatSignedRupees("3750"));
  expect(screen.getByTestId("ex-calc-result-return")).toHaveTextContent(formatXirr(replay(series.fund, { mode: "sip", amount: "5000", startMonth: "2026-01", dayOfMonth: 5, frequency: "monthly" }).xirrOrCagr));
  expect(screen.getByTestId("ex-calc-result-value").closest('[aria-live="polite"]')).not.toBeNull();
  expect(screen.getByTestId("ex-calc-chart")).toBeInTheDocument();
  expect(screen.getByTestId("ex-calc-insight")).toHaveTextContent(copy.calculator.noFall);
  expect(screen.getByTestId("ex-calc-disclaimer")).toHaveTextContent(copy.calculator.assumptions);
  for (const name of [copy.calculator.share, copy.calculator.save, copy.calculator.whatIf]) expect(screen.queryByRole("button", { name })).not.toBeInTheDocument();
});
it("switches to a one lakh lumpsum and hides SIP-only controls", () => {
  render(<CalculatorCard series={series} initial={monthly.input as CalcInput} />);
  fireEvent.click(screen.getByRole("button", { name: copy.calculator.lumpsum }));
  expect(screen.getByTestId("ex-calc-amount")).toHaveTextContent(formatRupees("100000"));
  expect(screen.getByRole("slider", { name: copy.calculator.sliderAmount })).toHaveValue("100000");
  answers(golden[3].expected);
  expect(screen.queryByText(copy.calculator.sipDate)).not.toBeInTheDocument();
  expect(screen.queryByText(copy.calculator.stepUp)).not.toBeInTheDocument();
});
it("replays the step-up input against the golden answers", () => {
  render(<CalculatorCard series={series} initial={golden[2].input as CalcInput} />);
  answers(golden[2].expected);
});
it("raises the SIP contribution after an annual anniversary", () => {
  const fund = Array.from({ length: 13 }, (_, i) => ({ date: `${2025 + Math.floor(i / 12)}-${String(i % 12 + 1).padStart(2, "0")}-28`, value: "10", data_flags: [] }));
  render(<CalculatorCard series={{ ...series, first_price_date: "2025-01-01", longest_period_months: 12, fund, benchmark: null }} initial={{ ...monthly.input as CalcInput, startMonth: "2025-01", stepUpPct: "10" }} />);
  expect(screen.getByTestId("ex-calc-result-invested")).toHaveTextContent(formatRupees("13100"));
});
it("disables presets longer than a young fund and explains the missing history", () => {
  render(<CalculatorCard series={series} />);
  for (const name of [copy.calculator.threeYears, copy.calculator.fiveYears]) expect(screen.getByRole("button", { name })).toBeDisabled();
  expect(screen.getByTestId("ex-state-too-new")).toHaveTextContent(copy.states.underOneYear);
});
it("keeps the result and omits the benchmark when comparison prices are null", () => {
  render(<CalculatorCard series={{ ...series, benchmark: null }} initial={monthly.input as CalcInput} />);
  answers(monthly.expected);
  expect(screen.queryByText(copy.calculator.sameMoney, { exact: false })).not.toBeInTheDocument();
  expect(screen.queryByText(copy.calculator.category, { exact: true })).not.toBeInTheDocument();
});
it("makes no network request after the first series load when inputs change", async () => {
  invalidateApiCache();
  const fetcher = vi.fn<typeof fetch>().mockResolvedValue(Response.json(series));
  vi.stubGlobal("fetch", fetcher);
  const loaded = await getCalcSeries(series.scheme_id);
  expect(fetcher).toHaveBeenCalledTimes(1);
  render(<CalculatorCard series={loaded} initial={monthly.input as CalcInput} />);
  fireEvent.change(screen.getByRole("slider", { name: copy.calculator.sliderAmount }), { target: { value: "2000" } });
  fireEvent.click(screen.getByRole("button", { name: copy.calculator.lumpsum }));
  fireEvent.click(screen.getByRole("button", { name: copy.calculator.sip }));
  await act(async () => {});
  expect(fetcher).toHaveBeenCalledTimes(1);
});
it("updates the four answers within fifty milliseconds of a slider change", async () => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "Date"] });
  render(<CalculatorCard series={series} initial={monthly.input as CalcInput} />);
  answers(monthly.expected);
  performance.mark("slider-start");
  fireEvent.change(screen.getByRole("slider", { name: copy.calculator.sliderAmount }), { target: { value: "2000" } });
  await act(async () => { await vi.advanceTimersByTimeAsync(49); });
  expect(screen.getByTestId("ex-calc-result-invested")).toHaveTextContent(formatRupees("6000"));
  expect(screen.getByTestId("ex-calc-result-value")).toHaveTextContent(formatRupees("7500"));
  expect(screen.getByTestId("ex-calc-result-gain")).toHaveTextContent(formatSignedRupees("1500"));
  expect(screen.getByTestId("ex-calc-result-return")).toHaveTextContent(formatXirr(monthly.expected.xirrOrCagr));
  performance.mark("slider-result");
  expect(performance.measure("slider-update", "slider-start", "slider-result").duration).toBeLessThan(50);
  performance.clearMarks(); performance.clearMeasures();
});
it("uses the plural too-new note for a two year fund", () => {
  render(<CalculatorCard series={{ ...series, longest_period_months: 24 }} />);
  expect(screen.getByTestId("ex-state-too-new")).toHaveTextContent(copy.states.tooNewPlural.replace("{years}", "2"));
});

it("slider_has_visible_track_and_end_labels", () => {
  render(<CalculatorCard series={series} />);
  expect(screen.getByTestId("qf-explore-calc-track")).toBeInTheDocument();
  expect(screen.getByText(formatRupees("500"))).toBeInTheDocument();
  expect(screen.getByText(formatRupees("100000"))).toBeInTheDocument();
  expect(screen.getByText("drag or type")).toBeInTheDocument();
});

it("typed_amount_updates_slider", () => {
  render(<CalculatorCard series={series} />);
  const input = screen.getByTestId("qf-explore-calc-amount-input");
  fireEvent.change(input, { target: { value: "25000" } });
  expect(screen.getByRole("slider", { name: copy.calculator.sliderAmount })).toHaveValue("25000");
});

it("slider_updates_typed_amount", () => {
  render(<CalculatorCard series={series} />);
  fireEvent.change(screen.getByRole("slider", { name: copy.calculator.sliderAmount }), { target: { value: "15000" } });
  expect(screen.getByTestId("qf-explore-calc-amount-input")).toHaveValue("15,000");
});

it("typed_amount_clamped_to_range", () => {
  render(<CalculatorCard series={series} />);
  const input = screen.getByTestId("qf-explore-calc-amount-input");
  fireEvent.change(input, { target: { value: "9999999" } });
  fireEvent.blur(input);
  expect(screen.getByRole("slider", { name: copy.calculator.sliderAmount })).toHaveValue("100000");
  expect(input).toHaveValue("1,00,000");
  fireEvent.change(input, { target: { value: "100" } });
  fireEvent.blur(input);
  expect(screen.getByRole("slider", { name: copy.calculator.sliderAmount })).toHaveValue("500");
  expect(input).toHaveValue("500");
});
