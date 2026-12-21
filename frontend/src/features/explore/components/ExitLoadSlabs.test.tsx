import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { formatDate, formatPercent } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import golden from "../fixtures/scheme_details.json";
import { schemeDetailsSchema } from "../types";
import { exploreSchemeFactsCopy as copy } from "../exploreCopy";
import { ExitLoadSlabs } from "./ExitLoadSlabs";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
function ready() {
  const value = checked(schemeDetailsSchema, structuredClone(golden));
  if (value.facts.status !== "ready") throw new Error("Expected ready facts golden");
  return { ...value, facts: value.facts };
}
function mount(value: unknown = structuredClone(golden)) {
  const data = checked(schemeDetailsSchema, value);
  if (data.facts.status !== "ready") throw new Error("Expected ready facts");
  return renderInShell(<ExitLoadSlabs exitLoad={data.facts.exit_load} />);
}
it("X1 shows ordered exit-load slabs with two decimal places, Nil and an effective date", () => {
  mount(); const card = screen.getByTestId("ex-facts-exit");
  expect(within(card).getByText(copy.exitTitle)).toBeInTheDocument();
  for (const name of Object.values(copy.exitColumns)) expect(within(card).getByRole("columnheader", { name: (n: string) => n === name })).toBeInTheDocument();
  const rows = within(card).getAllByTestId("ex-facts-exit-row"); expect(rows).toHaveLength(2);
  expect(rows.map(row => within(row).getAllByRole("cell").map(cell => cell.textContent))).toEqual([
    [copy.withinYear, formatPercent(golden.facts.exit_load.value.slabs[0].pct, { digits: 2 })], [copy.afterYear, copy.exitNil],
  ]);
  expect(screen.getByTestId("ex-facts-exit-effective").textContent).toBe(fill(copy.effective, { date: formatDate(golden.facts.exit_load.value.effective) }));
  expect(card).not.toHaveTextContent(/\b(score|rank)\b/i); expect(card.querySelector('[data-testid^="ex-score-"]')).toBeNull();
});
it("X2 writes whole years, other day counts, matching final slabs and a single open slab", () => {
  for (const [days, before, after] of [
    [730, fill(copy.withinYears, { n: 2 }), fill(copy.afterYears, { n: 2 })],
    [90, fill(copy.withinDays, { n: 90 }), fill(copy.afterDays, { n: 90 })],
    [null, copy.anyTime, null],
  ] as const) {
    const value = ready(); value.facts.exit_load = { state: "known", value: {
      effective: golden.facts.exit_load.value.effective,
      slabs: days === null ? [{ days_max: null, pct: "0.00" }] : [{ days_max: days, pct: "0.50" }, { days_max: null, pct: "0.00" }],
    } };
    const view = mount(value); const rows = screen.getAllByTestId("ex-facts-exit-row");
    expect(rows.map(row => within(row).getAllByRole("cell").map(cell => cell.textContent))).toEqual(after === null
      ? [[before, copy.exitNil]]
      : [[before, formatPercent("0.50", { digits: 2 })], [after, copy.exitNil]]);
    view.unmount();
  }
});
it("X3 states unknown exit load without inventing rows", () => {
  const value = ready(); value.facts.exit_load = { state: "unknown", value: null }; mount(value);
  expect(screen.getByTestId("ex-facts-exit-unknown").textContent).toBe(copy.exitUnknown);
  expect(screen.queryByTestId("ex-facts-exit-row")).not.toBeInTheDocument();
});
