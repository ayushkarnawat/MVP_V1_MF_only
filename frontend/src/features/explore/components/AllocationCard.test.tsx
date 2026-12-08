import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatPercent } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import * as api from "../api";
import { exploreCopy, exploreAllocationCopy as copy } from "../exploreCopy";
import { formatPoints } from "../exploreFormat";
import golden from "../fixtures/sector_history.json";
import { sectorHistorySchema } from "../types";
import type { SectorHistory } from "../types";
import { monthLabel } from "./MonthPicker";
import { AllocationCard } from "./AllocationCard";

const ID = golden.scheme_id;
const OTHER_ID = "00000000-0000-0000-0000-0000000004c2";
const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const data = () => checked(sectorHistorySchema, structuredClone(golden)) as SectorHistory;
beforeEach(() => { vi.spyOn(api, "getFundSectors").mockResolvedValue(data()); });
afterEach(() => vi.restoreAllMocks());
const mount = () => renderInShell(<AllocationCard schemeId={ID} />);
const ready = async () => { mount(); return screen.findByTestId("ex-sector-mix"); };
function figure(id: string, name: string, caption: string) {
  const element = screen.getByTestId(id);
  expect(element.tagName).toBe("FIGURE");
  expect(within(element).getByRole("img", { name: (n: string) => n === name })).toBeInTheDocument();
  expect(element.querySelector("figcaption")?.textContent).toBe(caption);
  return element;
}
it("A1 requests the initial twelve months with an abort signal", async () => {
  await ready(); expect(vi.mocked(api.getFundSectors).mock.calls[0]).toEqual([ID, 12, expect.any(AbortSignal)]);
});
it("A2 shows the latest asset allocation and omits the zero share", async () => {
  await ready(); expect(screen.getByText(copy.assetTitle)).toBeInTheDocument();
  expect(screen.getAllByText(monthLabel("2026-10-01")).length).toBeGreaterThan(0);
  const keys = ["equity", "debt", "cash"] as const;
  expect(screen.getAllByTestId("ex-sector-asset-item").map(el => [el.dataset.key, el.textContent])).toEqual(keys.map(key => [key, fill(copy.assetLabels[key], { pct: formatPercent(data().months[3].asset_mix[key], { digits: 0 }) })]));
});
it("A3 shows the latest market-cap split and omits the zero share", async () => {
  await ready(); expect(screen.getByText(copy.capTitle)).toBeInTheDocument();
  const keys = ["large", "mid", "other"] as const;
  expect(screen.getAllByTestId("ex-sector-cap-item").map(el => [el.dataset.key, el.textContent])).toEqual(keys.map(key => [key, fill(copy.capLabels[key], { pct: formatPercent(data().months[3].market_cap[key], { digits: 0 }) })]));
});
it("A4 captions a short mix history and limits a longer history to the last six points", async () => {
  await ready();
  const mix = figure("ex-sector-mix", copy.mixChartName, fill(copy.mixCaption, { from: monthLabel("2026-07-01"), to: monthLabel("2026-10-01") }));
  expect(mix).toHaveTextContent(copy.mixTitle);
  expect(mix).toHaveTextContent(fill(copy.mixSubLimited, { n: 4 }));
  expect(within(mix).getAllByTestId("ex-sector-mix-point").map(el => el.dataset.month)).toEqual(data().months.map(m => m.month)); cleanup();
  const value = structuredClone(golden) as SectorHistory;
  const dates = ["2026-02-01", "2026-03-01", "2026-04-01", "2026-05-01", "2026-06-01", "2026-07-01", "2026-08-01", "2026-09-01", "2026-10-01"];
  value.months = dates.map(month => ({ ...structuredClone(value.months[0]), month }));
  value.months_returned = 9; value.limited = false; value.history_from = dates[0];
  value.rotation = { months: dates.slice(1), sectors: value.rotation.sectors.map(sector => ({ ...sector, changes: dates.slice(1).map(() => "0.0000") })) };
  vi.mocked(api.getFundSectors).mockResolvedValue(checked(sectorHistorySchema, value));
  await ready();
  const longer = figure("ex-sector-mix", copy.mixChartName, fill(copy.mixCaption, { from: monthLabel(dates[3]), to: monthLabel(dates[8]) }));
  expect(within(longer).getAllByTestId("ex-sector-mix-point").map(el => el.dataset.month)).toEqual(dates.slice(-6));
  expect(longer).toHaveTextContent(fill(copy.mixSub, { n: 6 }));
  expect(longer).not.toHaveTextContent(fill(copy.mixSubLimited, { n: 6 }));
});
it("A5 names the start of limited history and hides it for unlimited history", async () => {
  await ready(); expect(screen.getByTestId("ex-sector-history-from").textContent).toBe(fill(copy.historyFrom, { month: monthLabel("2026-07-01") })); cleanup();
  const value = structuredClone(golden); value.limited = false;
  vi.mocked(api.getFundSectors).mockResolvedValue(checked(sectorHistorySchema, value));
  await ready(); expect(screen.queryByTestId("ex-sector-history-from")).not.toBeInTheDocument();
});
it("A6 captions the category comparison and keeps sector values in API order", async () => {
  await ready(); const vs = figure("ex-sector-vs", copy.vsChartName, copy.vsCaption);
  expect(vs).toHaveTextContent(copy.vsTitle); expect(vs).toHaveTextContent(copy.vsLegend);
  const source = data().vs_category; if (source.status !== "ready") throw new Error("Expected ready category golden");
  const rows = within(vs).getAllByTestId("ex-sector-vs-row");
  expect(rows.map(row => row.dataset.sector)).toEqual(source.sectors.map(row => row.sector));
  source.sectors.forEach((row, i) => {
    expect(rows[i]).toHaveTextContent(row.sector);
    expect(rows[i]).toHaveTextContent(formatPercent(row.weight, { digits: 0 }));
    expect(rows[i]).toHaveTextContent(fill(copy.vsDifference, { pts: formatPoints(row.difference, { digits: 1 }) }));
  });
});
it("A7 explains every missing category comparison while retaining the other sections", async () => {
  for (const reason of ["pool_under_minimum", "no_equity_holdings", "metrics_not_ready"] as const) {
    const value = structuredClone(golden) as SectorHistory;
    value.vs_category = { status: "unavailable", reason, pool_size: 2 };
    vi.mocked(api.getFundSectors).mockResolvedValue(checked(sectorHistorySchema, value));
    await ready(); expect(screen.getByTestId("ex-sector-vs-unavailable").textContent).toBe(copy.vsReasons[reason]);
    expect(screen.getAllByTestId("ex-sector-asset-item")).toHaveLength(3);
    expect(screen.getAllByTestId("ex-sector-cap-item")).toHaveLength(3);
    expect(screen.getByTestId("ex-sector-rotation")).toBeInTheDocument(); cleanup();
  }
});
it("A8 mounts the real rotation figure with its title and plain caption", async () => {
  await ready(); const rotation = figure("ex-sector-rotation", copy.rotationChartName, copy.rotationCaption);
  expect(rotation).toHaveTextContent(copy.rotationTitle);
  expect(rotation).toHaveTextContent(fill(copy.rotationSub, { n: 12 }));
});
it("A9 requests twenty-four months on selection and marks that choice pressed", async () => {
  await ready();
  const value = structuredClone(golden); value.requested_months = 24;
  vi.mocked(api.getFundSectors).mockResolvedValue(checked(sectorHistorySchema, value));
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.monthsOptions[24] }));
  await waitFor(() => expect(vi.mocked(api.getFundSectors).mock.calls[1]).toEqual([ID, 24, expect.any(AbortSignal)]));
  expect(screen.getByRole("button", { name: (n: string) => n === copy.monthsOptions[24] })).toHaveAttribute("aria-pressed", "true");
});
it("A10 explains unavailable holdings in the section itself", async () => {
  const value: Record<string, unknown> = structuredClone(golden);
  for (const key of Object.keys(value)) delete value[key];
  Object.assign(value, { status: "unavailable", reason: "no_holdings" });
  vi.mocked(api.getFundSectors).mockResolvedValue(checked(sectorHistorySchema, value));
  mount(); const reason = await screen.findByTestId("ex-sector-unavailable");
  expect(reason).toHaveTextContent(exploreCopy.states.holdingsUnavailable);
  expect(reason).toHaveTextContent(exploreCopy.states.sectionUnavailable);
  expect(screen.queryByTestId("ex-sector-mix")).not.toBeInTheDocument();
});
it("A11 isolates loading and failure, retries, and refetches a new scheme", async () => {
  vi.mocked(api.getFundSectors).mockImplementationOnce(() => new Promise(() => {}));
  const view = renderInShell(<><p data-testid="sibling">Sibling</p><AllocationCard schemeId={ID} /></>);
  expect(await screen.findByTestId("ex-sector-loading")).toBeInTheDocument();
  expect(screen.getByTestId("sibling")).toBeInTheDocument(); expect(view.container.querySelector("figure")).toBeNull(); cleanup();
  vi.mocked(api.getFundSectors).mockRejectedValueOnce(new ApiError(500, "x"));
  const next = renderInShell(<><p data-testid="sibling">Sibling</p><AllocationCard schemeId={ID} /></>);
  const error = await screen.findByTestId("ex-sector-error");
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
  const count = vi.mocked(api.getFundSectors).mock.calls.length;
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
  await screen.findByTestId("ex-sector-mix"); expect(api.getFundSectors).toHaveBeenCalledTimes(count + 1);
  next.rerender(<AllocationCard schemeId={OTHER_ID} />);
  await waitFor(() => expect(api.getFundSectors).toHaveBeenLastCalledWith(OTHER_ID, 12, expect.any(AbortSignal)));
});
it("shows neither scores nor ranks and gives every tone a textual sign", async () => {
  await ready(); const card = screen.getByTestId("ex-sector-card");
  expect(card.textContent).not.toMatch(/\brank\b|\bscore\b/i);
  expect(card.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  card.querySelectorAll("[data-tone]").forEach(el => expect(el.textContent).toMatch(/[+\-▲▼=≠]/));
});
