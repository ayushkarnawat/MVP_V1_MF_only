import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import { formatPercent } from "@/lib/format";
import type { Schema } from "../../individual-fund/fixtures/schema";
import { exploreCopy, exploreOverviewExtrasCopy as copy } from "../exploreCopy";
import { overviewSchema, whatChangedSchema, reportUnavailableSchema } from "../types";
import type { WhatChanged } from "../types";
import golden from "../fixtures/overview_report_ready.json";
import unavailable from "../fixtures/overview.json";
import { monthLabel } from "./MonthPicker";
import { WhatChangedStrip } from "./WhatChangedStrip";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
function changed(patch: (value: WhatChanged) => void = () => {}) {
  const value = checked(whatChangedSchema, structuredClone(golden.what_changed)); patch(value);
  checked(overviewSchema, { ...structuredClone(golden), what_changed: value }); return value;
}
function mount(data = changed()) { return renderInShell(<WhatChangedStrip data={data} />); }
it("draws manager and cost lines as grey chips in the mockup's chip weight", () => {
  const view = mount(changed(value => { value.lines = [
    { key: "manager", direction: "same" },
    { key: "manager", direction: "changed", names_added: ["A Rao"], names_removed: [] },
    { key: "cost", direction: "up", from: "0.63", to: "0.70" },
    { key: "cost", direction: "down", from: "0.63", to: "0.54" },
    { key: "cost", direction: "same", from: "0.63", to: "0.63" },
  ]; }));
  for (const chip of within(view.container).getAllByTestId("ex-ov-changed-line")) {
    expect(chip).toHaveAttribute("data-tone", "neutral");
    expect(chip.style.background).toBe("var(--ui-card)");
    expect(chip.style.color).toBe("var(--ui-text-muted)");
    expect(chip.style.fontWeight).toBe("var(--type-h1-weight)");
  }
});
it("shows the comparison months and lines in payload order", () => {
  const data = changed(); mount(data);
  expect(screen.getByRole("heading", { name: (n: string) => n === exploreCopy.fund.whatChanged })).toBeInTheDocument();
  expect(screen.getByTestId("ex-ov-changed-compare").textContent).toBe(fill(copy.compare, { month: monthLabel("2026-10-01"), previous: monthLabel("2026-09-01") }));
  expect(screen.getAllByTestId("ex-ov-changed-line").map(item => [item.dataset.key, item.dataset.direction])).toEqual(data.lines.map(item => [item.key, item.direction]));
});
it("describes stock, sector, manager and cost facts", () => {
  mount(); expect(screen.getAllByTestId("ex-ov-changed-line").map(item => item.textContent)).toEqual([
    fill(copy.newStocks, { n: 3 }), fill(copy.exitedStocks, { n: 2 }), fill(copy.sectorUp, { sector: "Banking" }), fill(copy.sectorDown, { sector: "IT" }), copy.managerSame, copy.costSame,
  ]);
});
it("uses singular wording for one new or exited stock", () => {
  mount(changed(value => { value.lines = [{ key: "new_stocks", direction: "up", count: 1 }, { key: "exited_stocks", direction: "down", count: 1 }]; }));
  expect(screen.getAllByTestId("ex-ov-changed-line").map(item => item.textContent)).toEqual([copy.newStock, copy.exitedStock]);
});
it("names changed managers and leaves out sentences for empty lists", () => {
  for (const [added, removed] of [[["A Rao"], ["B Shah", "C Iyer"]], [[], ["B Shah"]], [["A Rao"], []]]) {
    const view = mount(changed(value => { value.lines = [{ key: "manager", direction: "changed", names_added: added, names_removed: removed }]; }));
    const line = screen.getByTestId("ex-ov-changed-line");
    expect(line).toHaveTextContent(copy.managerChanged);
    const joined = fill(copy.managerJoined, { names: added.join(", ") }); const left = fill(copy.managerLeft, { names: removed.join(", ") });
    if (added.length) expect(line).toHaveTextContent(joined); else expect(line.textContent).not.toContain(joined);
    if (removed.length) expect(line).toHaveTextContent(left); else expect(line.textContent).not.toContain(left);
    if (added.length && removed.length) expect(line.textContent!.indexOf(joined)).toBeLessThan(line.textContent!.indexOf(left));
    view.unmount();
  }
});
it("formats upward and downward changes in cost", () => {
  for (const direction of ["up", "down"] as const) {
    const from = "0.63"; const to = direction === "up" ? "0.70" : "0.54";
    const view = mount(changed(value => { value.lines = [{ key: "cost", direction, from, to }]; }));
    expect(screen.getByTestId("ex-ov-changed-line").textContent).toBe(fill(direction === "up" ? copy.costUp : copy.costDown, { from: formatPercent(from, { digits: 2 }), to: formatPercent(to, { digits: 2 }) })); view.unmount();
  }
});
it("explains when no previous disclosure exists", () => {
  renderInShell(<WhatChangedStrip data={checked(reportUnavailableSchema, { status: "unavailable", reason: "no_previous_month" })} />);
  expect(screen.getByTestId("ex-ov-changed-unavailable").textContent).toBe(copy.noPreviousMonth);
});
it("renders nothing before changes are computed", () => {
  const { container } = renderInShell(<WhatChangedStrip data={checked(overviewSchema, unavailable).what_changed} />); expect(container).toBeEmptyDOMElement();
});
it("keeps fact lines without inventing comparison months", () => {
  mount(changed(value => { value.month = null; value.previous_month = null; value.lines = [{ key: "manager", direction: "same" }, { key: "cost", direction: "same", from: "0.63", to: "0.63" }]; }));
  expect(screen.queryByTestId("ex-ov-changed-compare")).not.toBeInTheDocument(); expect(screen.getAllByTestId("ex-ov-changed-line")).toHaveLength(2);
});
it("starts every directional line with a sign or arrow", () => {
  const { container } = mount(); for (const line of screen.getAllByTestId("ex-ov-changed-line")) expect(line.textContent).toMatch(/^[+−▲▼=≠]/);
  for (const item of container.querySelectorAll("[data-tone]")) expect(item.textContent).toMatch(/[+−\-▲▼=≠]/);
});
it("shows no score or rank", () => {
  const { container } = mount(); expect(screen.getByTestId("ex-ov-changed").textContent).not.toMatch(/\b(rank|score)\b/i);
  expect(container.querySelector('[data-testid^="ex-score-"]')).toBeNull();
});
