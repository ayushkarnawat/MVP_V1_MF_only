import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import { formatPercent } from "@/lib/format";
import type { Schema } from "../../individual-fund/fixtures/schema";
import { exploreOverviewExtrasCopy as copy } from "../exploreCopy";
import { formatRatio } from "../exploreFormat";
import { overviewSchema, numbersWithContextSchema, reportUnavailableSchema } from "../types";
import golden from "../fixtures/overview_report_ready.json";
import { ContextNumber } from "./ContextNumber";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
const data = checked(numbersWithContextSchema, checked(overviewSchema, golden).numbers_with_context);
function mount() { return renderInShell(<ContextNumber data={data} />); }
function items() { return screen.getAllByTestId("ex-ov-context-item"); }
it("shows five labelled context items in payload order", () => {
  mount(); expect(screen.getByRole("heading", { name: (n: string) => n === copy.contextTitle })).toBeInTheDocument();
  expect(items().map(item => item.dataset.key)).toEqual(data.items.map(item => item.key));
  data.items.forEach((item, index) => expect(within(items()[index]).getByText(copy.contextLabels[item.key])).toBeInTheDocument());
});
it("formats percents and ratios and keeps the drawdown sign", () => {
  mount(); data.items.forEach((item, index) => {
    expect(within(items()[index]).getByTestId("ex-ov-context-value").textContent).toBe(item.unit === "ratio" ? formatRatio(item.value) : formatPercent(item.value, { digits: 1 }));
  });
});
it("describes placement against similar funds", () => {
  mount(); for (const index of [0, 1]) expect(within(items()[index]).getByTestId("ex-ov-context-placement").textContent).toBe(fill(copy.contextBetter, { pct: formatPercent(data.items[index].placement!.pct, { digits: 0 }) }));
});
it("explains missing placement and shows a dash for a missing value", () => {
  mount(); expect(within(items()[3]).getByTestId("ex-ov-context-placement").textContent).toBe(copy.contextNoPlacement);
  expect(within(items()[4]).getByTestId("ex-ov-context-value").textContent).toBe("—");
  expect(within(items()[4]).queryByTestId("ex-ov-context-placement")).not.toBeInTheDocument();
});
it("renders nothing when context is unavailable for either reason", () => {
  for (const reason of ["not_computed_yet", "pool_under_minimum"]) {
    const { container, unmount } = renderInShell(<ContextNumber data={checked(reportUnavailableSchema, { status: "unavailable", reason })} />);
    expect(container).toBeEmptyDOMElement(); unmount();
  }
});
it("shows no score or rank and never relies on tone alone", () => {
  const { container } = mount(); expect(screen.getByTestId("ex-ov-context").textContent).not.toMatch(/\b(rank|score)\b/i);
  expect(container.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  for (const item of container.querySelectorAll("[data-tone]")) expect(item.textContent).toMatch(/[+−\-▲▼=≠]/);
});

it("key_number_shows_value_and_as_of_when_fields_present", () => {
  const cloned = structuredClone(data);
  cloned.items[4] = {
    ...cloned.items[4],
    value: null,
    expense_ratio_value: "0.38",
    expense_ratio_as_of: "2026-10",
  };
  renderInShell(<ContextNumber data={cloned} />);
  expect(within(items()[4]).getByTestId("ex-ov-context-value")).toHaveTextContent("0.38%");
  expect(within(items()[4]).getByTestId("ex-ov-context-as-of")).toHaveTextContent("as of Oct 2026");
});

it("key_number_unchanged_when_fields_absent", () => {
  mount();
  expect(within(items()[4]).getByTestId("ex-ov-context-value")).toHaveTextContent("—");
  expect(within(items()[4]).queryByTestId("ex-ov-context-as-of")).not.toBeInTheDocument();
});
