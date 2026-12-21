import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatPercent } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import * as api from "../api";
import { exploreAumFlowsCopy as copy } from "../exploreCopy";
import { formatCroreFromRupees } from "../exploreFormat";
import { exploreTerms } from "../exploreTerms";
import golden from "../fixtures/aum_flows.json";
import { aumFlowsSchema } from "../types";
import type { AumFlows } from "../types";
import { monthLabel } from "./MonthPicker";
import { AumChart } from "./AumChart";

const ID = golden.scheme_id;
const OTHER_ID = "00000000-0000-0000-0000-000000000092";
const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const data = () => checked(aumFlowsSchema, structuredClone(golden)) as AumFlows;
beforeEach(() => { vi.spyOn(api, "getAumFlows").mockResolvedValue(data()); });
afterEach(() => vi.restoreAllMocks());
const mount = () => renderInShell(<AumChart schemeId={ID} />);
const ready = async () => { mount(); return screen.findByTestId("ex-aum-table"); };
const tile = (key: string) => screen.getAllByTestId("ex-aum-tile").find(el => el.dataset.key === key)!;

it("F1 requests AUM and flows with an abort signal", async () => {
  await ready(); expect(vi.mocked(api.getAumFlows).mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]);
});
it("F2 shows four ordered tiles with crore, signed growth and month-only extrema", async () => {
  await ready();
  const tiles = screen.getAllByTestId("ex-aum-tile");
  expect(tiles.map(el => el.dataset.key)).toEqual(["latest", "growth", "highest", "outflow"]);
  [copy.tileLatest, copy.tileGrowth, copy.tileHighest, copy.tileOutflow].forEach((label, i) => expect(tiles[i]).toHaveTextContent(label));
  expect(tiles.map(el => within(el).getByTestId("ex-aum-tile-value").textContent)).toEqual([
    fill(copy.crore, { value: formatCroreFromRupees("9800000000.00") }),
    formatPercent("22.5000", { digits: 0, signed: true }), monthLabel("2026-09-30"), monthLabel("2026-06-30"),
  ]);
  expect(within(tiles[0]).getByTestId("ex-aum-tile-note").textContent).toBe(fill(copy.averageOf, { month: monthLabel("2026-09-30") }));
  expect(within(tiles[3]).getByTestId("ex-aum-estimate").textContent).toBe(copy.estimated);
  fireEvent.click(within(tiles[0]).getByRole("button", { name: (n: string) => n.includes(copy.tileLatest) }));
  expect(await screen.findByText(exploreTerms.aum)).toBeInTheDocument();
});
it("F3 explains missing growth when there is less than a year of history", async () => {
  const value = structuredClone(golden) as AumFlows;
  value.growth_1y_pct = { value: null, reason: "history_under_12_months" };
  vi.mocked(api.getAumFlows).mockResolvedValue(checked(aumFlowsSchema, value));
  await ready();
  expect(within(tile("growth")).getByTestId("ex-aum-tile-value").textContent).toBe("—");
  expect(within(tile("growth")).getByTestId("ex-aum-tile-note").textContent).toBe(copy.growthShort);
});
it("F4 explains the absence of an outflow and omits its estimate chip", async () => {
  const value = structuredClone(golden) as AumFlows; value.biggest_outflow = null;
  vi.mocked(api.getAumFlows).mockResolvedValue(checked(aumFlowsSchema, value));
  await ready();
  expect(within(tile("outflow")).getByTestId("ex-aum-tile-value").textContent).toBe("—");
  expect(within(tile("outflow")).getByTestId("ex-aum-tile-note").textContent).toBe(copy.noOutflow);
  expect(within(tile("outflow")).queryByTestId("ex-aum-estimate")).not.toBeInTheDocument();
});
it("F5 mounts the flows figure with its accessible name and method caption", async () => {
  await ready(); const figure = screen.getByTestId("ex-aum-flows");
  expect(figure.tagName).toBe("FIGURE");
  expect(figure).toHaveTextContent(copy.chartTitle.amfi_quarterly);
  expect(within(figure).getByRole("img", { name: (n: string) => n === copy.chartName })).toBeInTheDocument();
  expect(figure.querySelector("figcaption")?.textContent).toBe(copy.method);
});
it("F8 formats the history newest first and leaves unknown oldest changes as dashes", async () => {
  const table = await ready();
  expect(screen.getByText(copy.tableTitle)).toBeInTheDocument(); expect(screen.getByText(copy.tableSub.amfi_quarterly)).toBeInTheDocument();
  expect(within(table).getAllByRole("columnheader").map(el => el.textContent)).toEqual([copy.columns.period.amfi_quarterly, copy.columns.aum, copy.columns.change, copy.columns.growth]);
  const source = [...data().series].reverse(); const rows = within(table).getAllByTestId("ex-aum-row");
  expect(rows.map(el => el.dataset.period)).toEqual(source.map(point => point.period));
  source.forEach((point, i) => expect(within(rows[i]).getAllByRole("cell").map(el => el.textContent)).toEqual([
    monthLabel(point.period), formatCroreFromRupees(point.aum),
    formatCroreFromRupees(point.change, { signed: true }), formatPercent(point.growth_pct, { digits: 1, signed: true }),
  ]));
});
it("F9 labels disclosure data as monthly in both the chart and table", async () => {
  const value = structuredClone(golden); value.basis = "disclosure_monthly";
  vi.mocked(api.getAumFlows).mockResolvedValue(checked(aumFlowsSchema, value));
  const table = await ready();
  expect(screen.getByTestId("ex-aum-flows")).toHaveTextContent(copy.chartTitle.disclosure_monthly);
  expect(screen.getByText(copy.tableSub.disclosure_monthly)).toBeInTheDocument();
  expect(within(table).getByRole("columnheader", { name: (n: string) => n === copy.columns.period.disclosure_monthly })).toBeInTheDocument();
});
it("F10 explains missing AUM without rendering tiles, chart or table", async () => {
  const value: Record<string, unknown> = structuredClone(golden);
  for (const key of Object.keys(value)) delete value[key];
  Object.assign(value, { status: "unavailable", reason: "no_aum" });
  vi.mocked(api.getAumFlows).mockResolvedValue(checked(aumFlowsSchema, value));
  mount(); expect((await screen.findByTestId("ex-aum-unavailable")).textContent).toBe(copy.unavailable);
  for (const id of ["ex-aum-tile", "ex-aum-flows", "ex-aum-table"]) expect(screen.queryByTestId(id)).not.toBeInTheDocument();
});
it("F11 converts rupees to crore and never uses the list-row lakh rule", async () => {
  await ready(); expect(screen.getByTestId("ex-aum-card").textContent).not.toMatch(/\blakh\b|\d L\b/);
  expect(within(tile("latest")).getByTestId("ex-aum-tile-value").textContent).toBe(fill(copy.crore, { value: formatCroreFromRupees("9800000000.00") }));
});
it("F12 isolates loading and failure, retries, and refetches a new scheme", async () => {
  vi.mocked(api.getAumFlows).mockImplementationOnce(() => new Promise(() => {}));
  const view = renderInShell(<><p data-testid="sibling">Sibling</p><AumChart schemeId={ID} /></>);
  expect(await screen.findByTestId("ex-aum-loading")).toBeInTheDocument();
  expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(view.container.querySelector("figure")).toBeNull(); cleanup();
  vi.mocked(api.getAumFlows).mockRejectedValueOnce(new ApiError(500, "x"));
  const next = renderInShell(<><p data-testid="sibling">Sibling</p><AumChart schemeId={ID} /></>);
  const error = await screen.findByTestId("ex-aum-error"); expect(screen.getByTestId("sibling")).toBeInTheDocument();
  const count = vi.mocked(api.getAumFlows).mock.calls.length;
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
  await screen.findByTestId("ex-aum-table"); expect(api.getAumFlows).toHaveBeenCalledTimes(count + 1);
  next.rerender(<AumChart schemeId={OTHER_ID} />);
  await waitFor(() => expect(api.getAumFlows).toHaveBeenLastCalledWith(OTHER_ID, expect.any(AbortSignal)));
});
it("shows neither scores nor ranks and gives every tone a textual sign", async () => {
  await ready(); const card = screen.getByTestId("ex-aum-card");
  expect(card.textContent).not.toMatch(/\brank\b|\bscore\b/i);
  expect(card.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  card.querySelectorAll("[data-tone]").forEach(el => expect(el.textContent).toMatch(/[+\-▲▼=≠]/));
});
