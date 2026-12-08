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
it("F6 gives screen readers a table of market movement and estimated flow per period, outside the image", () => {
  const value = data(); renderInShell(<FlowsChart series={value.series} basis={value.basis} />);
  const table = screen.getByTestId("ex-aum-flows-table");
  expect(table.closest('[role="img"]')).toBeNull();
  expect(within(table).getAllByRole("columnheader").map(el => el.textContent)).toEqual([copy.columns.period[value.basis], copy.legendMarket, copy.legendFlow]);
  const rows = within(table).getAllByRole("row").slice(1);
  expect(rows).toHaveLength(value.series.length);
  value.series.forEach((point, i) => {
    const cells = within(rows[i]).getAllByRole("cell");
    expect(within(rows[i]).getByRole("rowheader")).toHaveTextContent(monthLabel(point.period));
    if (point.flow === null) return;
    expect(cells[0]).toHaveTextContent(formatCroreFromRupees(point.market_move, { signed: true }));
    expect(cells[1]).toHaveTextContent(formatCroreFromRupees(point.flow, { signed: true }));
  });
  screen.getAllByTestId("ex-aum-seg-flow").forEach(el => expect(el).not.toHaveAttribute("aria-label"));
  expect(screen.getByTestId("ex-aum-flows").querySelector('[role="img"] [tabindex]')).toBeNull();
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
    expect(within(screen.getByTestId("ex-aum-flows-table")).getAllByRole("cell")[0]).toHaveTextContent(copy.flowReasons[reason]);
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
