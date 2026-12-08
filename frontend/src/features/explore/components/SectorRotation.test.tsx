import { fireEvent, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import { exploreAllocationCopy as copy } from "../exploreCopy";
import { formatPoints } from "../exploreFormat";
import golden from "../fixtures/sector_history.json";
import { sectorHistorySchema } from "../types";
import type { SectorHistory, SectorMonths } from "../types";
import { monthLabel } from "./MonthPicker";
import { SectorRotation } from "./SectorRotation";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const data = () => checked(sectorHistorySchema, structuredClone(golden)) as SectorHistory;
it("A8 renders accessible month initials and signed rotation cells in API order", () => {
  const { rotation } = data();
  renderInShell(<SectorRotation rotation={rotation} months={12} onMonths={vi.fn()} />);
  const figure = screen.getByTestId("ex-sector-rotation");
  expect(figure.tagName).toBe("FIGURE");
  expect(figure).toHaveTextContent(copy.rotationTitle);
  expect(figure).toHaveTextContent(fill(copy.rotationSub, { n: 12 }));
  expect(within(figure).getByRole("img", { name: (n: string) => n === copy.rotationChartName })).toBeInTheDocument();
  expect(figure.querySelector("figcaption")?.textContent).toBe(copy.rotationCaption);
  const heads = within(figure).getAllByTestId("ex-sector-rotation-head");
  expect(heads.map(el => el.getAttribute("aria-label"))).toEqual(rotation.months.map(monthLabel));
  expect(heads.map(el => el.textContent)).toEqual(rotation.months.map(m => monthLabel(m).slice(0, 1)));
  const rows = within(figure).getAllByTestId("ex-sector-rotation-row");
  expect(rows.map(el => el.dataset.sector)).toEqual(rotation.sectors.map(row => row.sector));
  rotation.sectors.forEach((row, i) => {
    expect(rows[i]).toHaveTextContent(row.sector);
    const cells = within(rows[i]).getAllByTestId("ex-sector-rotation-cell");
    expect(cells.map(el => el.dataset.month)).toEqual(rotation.months);
    expect(cells.map(el => el.textContent)).toEqual(row.changes.map(v => formatPoints(v, { digits: 0 })));
  });
  figure.querySelectorAll("[data-tone]").forEach(el => expect(el.textContent).toMatch(/[+\-▲▼=≠]/));
});
it("A8b exposes every sector and signed value as a table", () => {
  const { rotation } = data();
  renderInShell(<SectorRotation rotation={rotation} months={12} onMonths={vi.fn()} />);
  const table = within(screen.getByTestId("ex-sector-rotation")).getByRole("table", { name: (n: string) => n === copy.rotationChartName });
  expect(table).toHaveClass("sr-only");
  expect(within(table).getAllByRole("columnheader").map(el => el.textContent)).toEqual(rotation.months.map(monthLabel));
  const rows = within(table).getAllByRole("row").slice(1);
  rotation.sectors.forEach((row, i) => {
    expect(within(rows[i]).getByRole("rowheader").textContent).toBe(row.sector);
    expect(within(rows[i]).getAllByRole("cell").map(el => el.textContent)).toEqual(row.changes.map(change => formatPoints(change, { digits: 0 })));
  });
});
it("A9 offers all three windows, emits the choice and reflects the controlled pressed state", () => {
  const onMonths = vi.fn(); const { rotation } = data();
  const view = renderInShell(<SectorRotation rotation={rotation} months={12} onMonths={onMonths} />);
  const group = screen.getByTestId("ex-sector-rotation-months"); expect(group).toHaveAttribute("role", "group");
  expect(within(group).getAllByRole("button")).toHaveLength(3);
  for (const months of [12, 24, 36] as SectorMonths[]) {
    expect(within(group).getByRole("button", { name: (n: string) => n === copy.monthsOptions[months] })).toHaveAttribute("aria-pressed", String(months === 12));
  }
  fireEvent.click(within(group).getByRole("button", { name: (n: string) => n === copy.monthsOptions[24] }));
  expect(onMonths).toHaveBeenCalledTimes(1); expect(onMonths).toHaveBeenCalledWith(24);
  view.rerender(<SectorRotation rotation={rotation} months={24} onMonths={onMonths} />);
  expect(screen.getByRole("button", { name: (n: string) => n === copy.monthsOptions[24] })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByRole("button", { name: (n: string) => n === copy.monthsOptions[12] })).toHaveAttribute("aria-pressed", "false");
});
