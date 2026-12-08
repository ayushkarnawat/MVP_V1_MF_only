import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import { formatCompactRupees, formatPercent } from "@/lib/format";
import type { Schema } from "../../individual-fund/fixtures/schema";
import { exploreCopy, exploreExpensesCopy as copy } from "../exploreCopy";
import { expenseHistorySchema, expenseHistoryReadySchema, longRunSchema } from "../types";
import golden from "../fixtures/expenses.json";
import { LongRunEffect } from "./LongRunEffect";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
const expenses = checked(expenseHistoryReadySchema, checked(expenseHistorySchema, golden));
const longRun = checked(longRunSchema, expenses.long_run);
function mount() { return renderInShell(<LongRunEffect longRun={longRun} reason={null} planLabel={exploreCopy.variant.direct} />); }
it("shows the stated assumptions and three named illustration lines in payload order", () => {
  mount(); const figure = screen.getByTestId("ex-exp-long-run"); expect(figure.tagName).toBe("FIGURE"); const chart = within(figure);
  for (const text of [fill(copy.longRunTitle, { years: 15 }), fill(copy.longRunSub, { principal: formatCompactRupees("1000000"), rate: formatPercent("12", { digits: 0 }) }), copy.endsAt, copy.illustration]) expect(chart.getByText(text)).toBeInTheDocument();
  expect(chart.getAllByRole("img")).toHaveLength(1); expect(chart.getByRole("img", { name: (n: string) => n === copy.longRunChartName })).toBeInTheDocument(); expect(figure.querySelector("figcaption")?.textContent).toBe(copy.longRunCaption);
  const lines = chart.getAllByTestId("ex-exp-long-run-line"); expect(lines.map(item => item.dataset.key)).toEqual(longRun.lines.map(item => item.key));
  const labels = [fill(copy.lineThisFund, { plan: exploreCopy.variant.direct }), fill(copy.lineCategory, { plan: exploreCopy.variant.direct }), fill(copy.lineOtherPlan, { plan: exploreCopy.variant.regular })];
  longRun.lines.forEach((line, index) => { expect(within(lines[index]).getByText(labels[index])).toBeInTheDocument(); expect(within(lines[index]).getByText(formatCompactRupees(line.end_value))).toBeInTheDocument(); });
});
it("explains when the plan or expense ratio is unknown", () => {
  const value = structuredClone(expenses); value.long_run = null; value.long_run_reason = "plan_or_ter_unknown";
  const data = checked(expenseHistoryReadySchema, checked(expenseHistorySchema, value));
  const { container } = renderInShell(<LongRunEffect longRun={data.long_run} reason={data.long_run_reason} planLabel={exploreCopy.variant.direct} />);
  expect(screen.getByTestId("ex-exp-long-run-unavailable").textContent).toBe(copy.longRunUnknown); expect(container.querySelector("figure")).toBeNull();
});
it("renders nothing when no illustration or reason is supplied", () => {
  const value = structuredClone(expenses); value.long_run = null; value.long_run_reason = null;
  const data = checked(expenseHistoryReadySchema, checked(expenseHistorySchema, value));
  const { container } = renderInShell(<LongRunEffect longRun={data.long_run} reason={data.long_run_reason} planLabel={exploreCopy.variant.direct} />); expect(container).toBeEmptyDOMElement();
});
it("makes no forecast promise", () => {
  mount(); expect(screen.getByTestId("ex-exp-long-run").textContent).not.toMatch(/\b(will|guarantee\w*|expected)\b/i);
});
it("shows no score or rank and never relies on tone alone", () => {
  const { container } = mount(); expect(screen.getByTestId("ex-exp-long-run").textContent).not.toMatch(/\b(rank|score)\b/i);
  expect(container.querySelector('[data-testid^="ex-score-"]')).toBeNull(); for (const item of container.querySelectorAll("[data-tone]")) expect(item.textContent).toMatch(/[+−\-▲▼=≠]/);
});
