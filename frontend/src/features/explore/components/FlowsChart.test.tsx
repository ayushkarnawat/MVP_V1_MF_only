import { cleanup, fireEvent, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import { exploreAumFlowsCopy as copy } from "../exploreCopy";
import { formatCroreFromRupees } from "../exploreFormat";
import { exploreTerms } from "../exploreTerms";
import golden from "../fixtures/aum_flows.json";
import { aumFlowsSchema } from "../types";
import type { AumFlows } from "../types";
import { monthLabel } from "./MonthPicker";
import { FlowsChart } from "./FlowsChart";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const data = () => checked(aumFlowsSchema, structuredClone(golden)) as AumFlows;
it("F5 captions the quarterly chart, labels estimated flow and keeps oldest-first API order", async () => {
  const value = data(); renderInShell(<FlowsChart series={value.series} basis={value.basis} />);
  const figure = screen.getByTestId("ex-aum-flows");
  expect(figure.tagName).toBe("FIGURE");
  for (const text of [copy.chartTitle.amfi_quarterly, copy.chartSub, copy.legendMarket, copy.legendFlow]) expect(figure).toHaveTextContent(text);
  expect(within(figure).getByRole("img", { name: (n: string) => n === copy.chartName })).toBeInTheDocument();
  expect(figure.querySelector("figcaption")?.textContent).toBe(copy.method);
  expect(within(figure).getAllByTestId("ex-aum-flow-period").map(el => el.dataset.period)).toEqual(value.series.map(point => point.period));
  fireEvent.click(within(figure).getByRole("button", { name: (n: string) => n.includes(copy.legendFlow) }));
  expect(await screen.findByText(exploreTerms.flows)).toBeInTheDocument();
});
it("F6 names each segment by cause, period and signed crore value", () => {
  const value = data(); renderInShell(<FlowsChart series={value.series} basis={value.basis} />);
  const periods = screen.getAllByTestId("ex-aum-flow-period");
  value.series.forEach((point, i) => {
    if (point.flow === null) return;
    expect(within(periods[i]).getByTestId("ex-aum-seg-market")).toHaveAttribute("aria-label", fill(copy.segment, {
      label: copy.legendMarket, period: monthLabel(point.period), value: formatCroreFromRupees(point.market_move, { signed: true }),
    }));
    expect(within(periods[i]).getByTestId("ex-aum-seg-flow")).toHaveAttribute("aria-label", fill(copy.segment, {
      label: copy.legendFlow, period: monthLabel(point.period), value: formatCroreFromRupees(point.flow, { signed: true }),
    }));
  });
  screen.getAllByTestId("ex-aum-seg-flow").forEach(el => expect(el.getAttribute("aria-label")).toContain(copy.legendFlow));
  screen.getByTestId("ex-aum-flows").querySelectorAll("[data-tone]").forEach(el => expect(el.textContent).toMatch(/[+\-▲▼=≠]/));
});
it("F7 explains each missing estimate without drawing either segment for that period", () => {
  for (const reason of ["first_point", "no_price_history", "gap_over_quarter", "no_price_near_period_end"] as const) {
    const value = structuredClone(golden) as AumFlows;
    value.series[0].flow_reason = reason; value.series[0].flow = null; value.series[0].market_move = null;
    const result = checked(aumFlowsSchema, value) as AumFlows;
    renderInShell(<FlowsChart series={result.series} basis={result.basis} />);
    const period = screen.getAllByTestId("ex-aum-flow-period")[0];
    expect(period).toHaveAttribute("data-flow-reason", reason);
    expect(period).toHaveTextContent(copy.flowReasons[reason]);
    expect(within(period).queryByTestId("ex-aum-seg-market")).not.toBeInTheDocument();
    expect(within(period).queryByTestId("ex-aum-seg-flow")).not.toBeInTheDocument(); cleanup();
  }
});
it("F9 uses the monthly chart title for disclosure data", () => {
  const value = structuredClone(golden); value.basis = "disclosure_monthly";
  const result = checked(aumFlowsSchema, value) as AumFlows;
  renderInShell(<FlowsChart series={result.series} basis={result.basis} />);
  expect(screen.getByTestId("ex-aum-flows")).toHaveTextContent(copy.chartTitle.disclosure_monthly);
  expect(screen.getByTestId("ex-aum-flows")).not.toHaveTextContent(copy.chartTitle.amfi_quarterly);
});
