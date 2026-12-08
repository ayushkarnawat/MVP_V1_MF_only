import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { ApiError } from "@/lib/apiClient";
import { formatPercent } from "@/lib/format";
import type { Schema } from "../../individual-fund/fixtures/schema";
import * as api from "../api";
import { exploreCopy, exploreExpensesCopy as copy } from "../exploreCopy";
import { exploreTerms } from "../exploreTerms";
import { formatRatio } from "../exploreFormat";
import { expenseHistorySchema, expenseHistoryReadySchema } from "../types";
import type { ExpenseHistory as ExpenseHistoryData } from "../types";
import golden from "../fixtures/expenses.json";
import { monthLabel } from "./MonthPicker";
import { ExpenseHistory } from "./ExpenseHistory";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
const expenses = checked(expenseHistoryReadySchema, checked(expenseHistorySchema, golden));
const ID = expenses.scheme_id;
afterEach(() => vi.restoreAllMocks());
function variant(patch: (value: ExpenseHistoryData) => void) { const value = structuredClone(expenses); patch(value); return checked(expenseHistorySchema, value); }
function mount(value: ReturnType<typeof variant> = expenses) {
  const spy = vi.spyOn(api, "getExpenseHistory").mockResolvedValue(value);
  return { ...renderInShell(<ExpenseHistory schemeId={ID} />), spy };
}
function tile(key: string) { const item = screen.getAllByTestId("ex-exp-tile").find(item => item.dataset.key === key); if (!item) throw new Error(key); return within(item); }
async function ready() { return screen.findByTestId("ex-exp-card"); }
it("lists every month's expense ratio in a hidden table", async () => {
  for (const missingMonth of [false, true]) {
    const data = variant(value => { if (missingMonth && value.regular) value.regular.series.shift(); });
    if (data.status !== "ready") throw new Error(data.status);
    const view = mount(data);
    const figure = await screen.findByTestId("ex-exp-history");
    const table = within(figure).getByRole("table", { name: (n: string) => n === copy.historyTable.caption });
    expect(table).toHaveClass("sr-only");
    expect(within(table).getAllByRole("columnheader").map(el => el.textContent)).toEqual([copy.historyTable.ratio, copy.historyTable.month, exploreCopy.variant.direct, exploreCopy.variant.regular]);
    const months = [...new Set([...(data.direct?.series ?? []), ...(data.regular?.series ?? [])].map(point => point.month))].sort();
    const rows = within(table).getAllByRole("row").slice(2);
    expect(within(table).getAllByRole("rowheader").map(el => el.textContent)).toEqual(months.map(monthLabel));
    months.forEach((month, index) => {
      expect(within(rows[index]).getAllByRole("cell").map(el => el.textContent)).toEqual([data.direct, data.regular].map(plan => {
        const point = plan?.series.find(point => point.month === month);
        return point ? formatRatio(point.ter, 2) : copy.historyTable.empty;
      }));
    });
    if (missingMonth) expect(within(rows[0]).getAllByRole("cell")[1]).toHaveTextContent(copy.historyTable.empty);
    view.unmount(); vi.restoreAllMocks();
  }
});
it("labels a single-plan expense table without a plan group", async () => {
  mount(variant(value => { value.regular = null; }));
  const figure = await screen.findByTestId("ex-exp-history");
  const table = within(figure).getByRole("table", { name: (n: string) => n === copy.historyTable.caption });
  expect(within(table).getAllByRole("columnheader").map(el => el.textContent)).toEqual([copy.historyTable.month, copy.historyTable.ratio]);
});
it("requests expense history and forwards an abort signal", async () => {
  const { spy } = mount(); await ready(); expect(spy.mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]);
});
it("shows four labelled expense tiles in order", async () => {
  mount(); await ready(); expect(screen.getAllByTestId("ex-exp-tile").map(item => item.dataset.key)).toEqual(["direct", "regular", "category", "change"]);
  for (const [key, label] of [["direct", copy.tileDirect], ["regular", copy.tileRegular], ["category", fill(copy.tileCategory, { plan: exploreCopy.variant.direct })], ["change", copy.tileChange]]) expect(tile(key).getByText(label)).toBeInTheDocument();
  for (const [key, value] of [["direct", "0.63"], ["regular", "1.54"], ["category", "0.6650"]]) expect(tile(key).getByTestId("ex-exp-tile-value").textContent).toBe(formatPercent(value, { digits: 2 }));
});
it("explains why a twelve-month change is not available yet", async () => {
  mount(); await ready(); expect(tile("change").getByTestId("ex-exp-tile-value").textContent).toBe("—"); expect(tile("change").getByTestId("ex-exp-tile-note").textContent).toBe(copy.changeShort);
});
it("shows an arrow for changed cost and an equals sign for no change", async () => {
  for (const [value, expected] of [["-0.09", fill(copy.changeDown, { pct: formatPercent("0.09", { digits: 2 }) })], ["0.05", fill(copy.changeUp, { pct: formatPercent("0.05", { digits: 2 }) })], ["0.00", copy.changeSame]]) {
    const view = mount(variant(data => { data.change_12m = { value, reason: null }; })); await ready();
    expect(tile("change").getByTestId("ex-exp-tile-value").textContent).toBe(expected);
    for (const item of view.container.querySelectorAll("[data-tone]")) expect(item.textContent).toMatch(/[+−\-▲▼=≠]/);
    view.unmount(); vi.restoreAllMocks();
  }
});
it("shows both history series with a name, caption, legend and expense term tip", async () => {
  mount(); const figure = await screen.findByTestId("ex-exp-history"); expect(figure.tagName).toBe("FIGURE"); const chart = within(figure);
  for (const text of [copy.historyTitle, copy.historySub]) expect(chart.getByText(text)).toBeInTheDocument();
  for (const plan of [exploreCopy.variant.direct, exploreCopy.variant.regular]) expect(chart.getByText(plan, { selector: "span" })).toBeInTheDocument();
  expect(chart.getAllByRole("img")).toHaveLength(1); expect(chart.getByRole("img", { name: (n: string) => n === copy.historyChartName })).toBeInTheDocument();
  expect(figure.querySelector("figcaption")?.textContent).toBe(copy.historyCaption);
  expect(chart.getAllByTestId("ex-exp-history-series").map(item => [item.dataset.plan, item.dataset.points])).toEqual([["direct", "4"], ["regular", "4"]]);
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n.includes(copy.historyTitle) })); expect(await screen.findByText(exploreTerms.expense_ratio)).toBeInTheDocument();
});
it("dates the start of the available expense history", async () => {
  mount(); expect((await screen.findByTestId("ex-exp-history-from")).textContent).toBe(fill(copy.historyFrom, { month: monthLabel("2026-08-01") }));
});
it("keeps a missing Regular value as a dash and charts only Direct", async () => {
  mount(variant(value => { value.regular = null; })); await ready(); expect(tile("regular").getByTestId("ex-exp-tile-value").textContent).toBe("—");
  const chart = within(screen.getByTestId("ex-exp-history")); expect(chart.getAllByTestId("ex-exp-history-series").map(item => item.dataset.plan)).toEqual(["direct"]);
  expect(chart.getByText(exploreCopy.variant.direct)).toBeInTheDocument(); expect(chart.queryByText(exploreCopy.variant.regular)).not.toBeInTheDocument();
});
it("explains both reasons for a missing category median", async () => {
  for (const reason of ["metrics_not_ready", "pool_under_minimum"] as const) {
    const view = mount(variant(value => { value.category.median = null; value.category.gap_bps = null; value.category.reason = reason; })); await ready();
    expect(tile("category").getByTestId("ex-exp-tile-value").textContent).toBe("—"); expect(tile("category").getByTestId("ex-exp-tile-note").textContent).toBe(copy.categoryReasons[reason]); view.unmount(); vi.restoreAllMocks();
  }
});
it("labels the category median without guessing an unknown plan", async () => {
  mount(variant(value => { value.category.plan = null; })); await ready(); expect(tile("category").getByText(copy.tileCategoryNoPlan)).toBeInTheDocument();
});
it("explains unavailable expense history without tiles or charts", async () => {
  const { container } = mount(checked(expenseHistorySchema, { status: "unavailable", reason: "no_ter_history" }));
  expect((await screen.findByTestId("ex-exp-unavailable")).textContent).toBe(copy.unavailable); expect(screen.queryByTestId("ex-exp-tile")).not.toBeInTheDocument(); expect(container.querySelector("figure")).toBeNull();
});
it("keeps loading and failure local, retries, and refetches a new scheme without scores", async () => {
  const spy = vi.spyOn(api, "getExpenseHistory").mockImplementation(() => new Promise(() => {}));
  const view = renderInShell(<><ExpenseHistory schemeId={ID} /><p data-testid="sibling">Sibling</p></>);
  expect(await screen.findByTestId("ex-exp-loading")).toBeInTheDocument(); expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(screen.queryByTestId("ex-exp-tile")).not.toBeInTheDocument(); expect(view.container.querySelector("figure")).toBeNull(); view.unmount();
  spy.mockRejectedValue(new ApiError(500, "x")); const failed = renderInShell(<><ExpenseHistory schemeId={ID} /><p data-testid="sibling">Sibling</p></>);
  const error = await screen.findByTestId("ex-exp-error"); expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(screen.queryByTestId("ex-exp-tile")).not.toBeInTheDocument(); expect(failed.container.querySelector("figure")).toBeNull();
  const calls = spy.mock.calls.length; spy.mockResolvedValue(expenses); fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" })); await ready(); expect(spy).toHaveBeenCalledTimes(calls + 1);
  const next = "00000000-0000-0000-0000-00000000005c"; failed.rerender(<><ExpenseHistory schemeId={next} /><p data-testid="sibling">Sibling</p></>);
  await waitFor(() => expect(spy).toHaveBeenLastCalledWith(next, expect.any(AbortSignal))); await ready();
  expect(screen.getByTestId("ex-exp-card").textContent).not.toMatch(/\b(rank|score)\b/i); expect(failed.container.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  for (const item of failed.container.querySelectorAll("[data-tone]")) expect(item.textContent).toMatch(/[+−\-▲▼=≠]/);
});
