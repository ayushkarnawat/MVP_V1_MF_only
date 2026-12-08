import { fireEvent, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { formatPercent } from "@/lib/format";
import { formatCrore } from "../exploreFormat";
import { exploreScreenerPageCopy as copy, exploreScreenerCopy as filters } from "../exploreCopy";
import { DEFAULT_SCREENER_FILTERS, type ScreenerFilterValues } from "../screenerFilters";
import categories from "../fixtures/categories.json";
import amcs from "../fixtures/amcs.json";
import { AppliedFilters } from "./AppliedFilters";

const fill = (template: string, values: Record<string, string>) => template.replace(/\{(\w+)\}/g, (_, key: string) => values[key]);
const categoryOptions = categories.rows.map(row => ({ value: row.key, label: row.name }));
const amcOptions = amcs.rows.map(row => ({ value: row.key, label: row.name }));
const values: ScreenerFilterValues = { ...DEFAULT_SCREENER_FILTERS, category: categoryOptions[0].value, amc: amcOptions[0].value, sizeMin: "1000", costMax: "1.0", ret3yMin: "15", risk: "high", historyMin: 3 };
const labels = [categoryOptions[0].label, amcOptions[0].label,
  fill(copy.chipSize, { x: formatCrore(values.sizeMin) }),
  fill(copy.chipCost, { x: formatPercent(values.costMax, { digits: 1 }).replace("%", "") }),
  fill(copy.chipReturn, { x: formatPercent(values.ret3yMin, { digits: 0 }).replace("%", "") }),
  fill(copy.chipRisk, { band: filters.riskHigh }), fill(copy.chipHistory, { label: filters.historyValue(3) })];
function setup(value = values, total: number | null = 112) {
  const onChange = vi.fn();
  const view = renderInShell(<AppliedFilters values={value} categories={categoryOptions} amcs={amcOptions} total={total} onChange={onChange} />);
  return { ...view, onChange };
}

it("orders all seven chips and never makes a plan chip", () => {
  setup();
  expect(screen.getByRole("group", { name: (n: string) => n === copy.appliedLabel })).toBe(screen.getByTestId("ex-screen-chips"));
  const chips = screen.getAllByTestId("ex-screen-chip");
  expect(chips).toHaveLength(labels.length);
  chips.forEach((chip, i) => {
    expect(chip).toHaveTextContent(labels[i]);
    expect(screen.getByRole("button", { name: (n: string) => n === fill(copy.removeFilter, { name: labels[i] }) })).toBeVisible();
  });
  expect(screen.queryByText(filters.plan)).toBeNull();
});

it("removes only the pressed filter from a complete new values object", () => {
  const { onChange } = setup();
  const keys = ["category", "amc", "sizeMin", "costMax", "ret3yMin", "risk", "historyMin"] as const;
  const before = structuredClone(values);
  screen.getAllByTestId("ex-screen-chip-remove").forEach((button, i) => {
    fireEvent.click(button);
    expect(onChange.mock.calls[i][0]).toEqual({ ...values, [keys[i]]: null });
    expect(onChange.mock.calls[i][0]).not.toBe(values);
  });
  expect(values).toEqual(before);
});

it("announces plural singular and pending match counts", () => {
  const view = setup();
  expect(screen.getByTestId("ex-screen-count")).toHaveRole("status");
  expect(screen.getByTestId("ex-screen-count")).toHaveTextContent(fill(copy.matchCount, { n: "112" }));
  view.rerender(<AppliedFilters values={values} categories={categoryOptions} amcs={amcOptions} total={1} onChange={view.onChange} />);
  expect(screen.getByTestId("ex-screen-count")).toHaveTextContent(copy.matchCountOne);
  view.rerender(<AppliedFilters values={values} categories={categoryOptions} amcs={amcOptions} total={null} onChange={view.onChange} />);
  expect(screen.getByTestId("ex-screen-count")).toBeEmptyDOMElement();
});

it("moves focus to the next chip then to the count when the last chip is removed", () => {
  const initial = { ...DEFAULT_SCREENER_FILTERS, category: values.category, costMax: values.costMax };
  const view = setup(initial);
  const first = screen.getAllByTestId("ex-screen-chip-remove")[0]; first.focus(); fireEvent.click(first);
  view.rerender(<AppliedFilters values={{ ...initial, category: null }} categories={categoryOptions} amcs={amcOptions} total={2} onChange={view.onChange} />);
  expect(screen.getByTestId("ex-screen-chip-remove")).toHaveFocus();
  fireEvent.click(screen.getByTestId("ex-screen-chip-remove"));
  view.rerender(<AppliedFilters values={DEFAULT_SCREENER_FILTERS} categories={categoryOptions} amcs={amcOptions} total={2} onChange={view.onChange} />);
  expect(screen.getByTestId("ex-screen-count")).toHaveFocus();
  expect(screen.queryByTestId("ex-screen-chip")).toBeNull();
});
