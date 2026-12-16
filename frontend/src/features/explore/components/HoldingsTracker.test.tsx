import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatDate, formatPercent } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import { paths } from "@/shell/nav/paths";
import { buildRegistry } from "@/shell/registry/buildRegistry";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import * as api from "../api";
import { exploreCopy, exploreHoldingsTrackerCopy as copy, exploreMonthPickerCopy } from "../exploreCopy";
import { formatCompactCount, formatPoints } from "../exploreFormat";
import monthsGolden from "../fixtures/holdings_months.json";
import changesGolden from "../fixtures/holdings_changes.json";
import { holdingsChangesSchema, holdingsMonthsSchema } from "../types";
import type { HoldingsChanges, HoldingsMonths, HoldingsUnavailable } from "../types";
import { monthLabel } from "./MonthPicker";
import { HoldingsTracker } from "./HoldingsTracker";

const ID = monthsGolden.scheme_id;
const OTHER_ID = "00000000-0000-0000-0000-0000000004b2";
const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const months = () => checked(holdingsMonthsSchema, structuredClone(monthsGolden)) as HoldingsMonths;
const changes = () => checked(holdingsChangesSchema, structuredClone(changesGolden)) as HoldingsChanges;
function unavailable(reason: HoldingsUnavailable["reason"], month?: string) {
  const value: Record<string, unknown> = structuredClone(changesGolden);
  for (const key of Object.keys(value)) delete value[key];
  Object.assign(value, { status: "unavailable", reason }, month === undefined ? {} : { month });
  return checked(holdingsChangesSchema, value);
}
beforeEach(() => {
  vi.spyOn(api, "getHoldingsMonths").mockResolvedValue(months());
  vi.spyOn(api, "getHoldingsChanges").mockResolvedValue(changes());
});
afterEach(() => vi.restoreAllMocks());
const mount = () => renderInShell(<HoldingsTracker schemeId={ID} />);
const ready = async () => { mount(); return screen.findByTestId("ex-track-table"); };

it("links each stock with an ISIN to its stock page", async () => {
  const value = changes(); value.rows[0].isin = null;
  vi.mocked(api.getHoldingsChanges).mockResolvedValue(value);
  // Stock routing is still a placeholder in this lane; integration owns activation.
  renderInShell(<HoldingsTracker schemeId={ID} />, { routes: buildRegistry().map(route => route.id === "explore-stock" ? { ...route, status: "live" as const } : route) });
  const table = await screen.findByTestId("ex-track-table");
  const rows = within(table).getAllByTestId("ex-track-row");
  value.rows.forEach((row, index) => {
    const scope = within(rows[index]);
    if (row.isin !== null) {
      expect(scope.getByRole("link", { name: (n: string) => n === row.name })).toHaveAttribute("href", paths.explore.stock(row.isin));
    } else {
      expect(scope.queryByRole("link")).toBeNull();
      expect(scope.getByText(row.name)).toBeInTheDocument();
    }
  });
});

it("T1 requests the month list and latest changes with abort signals", async () => {
  await ready();
  expect(vi.mocked(api.getHoldingsMonths).mock.calls[0]).toEqual([ID, expect.any(AbortSignal)]);
  expect(vi.mocked(api.getHoldingsChanges).mock.calls[0]).toEqual([ID, undefined, expect.any(AbortSignal)]);
});
it("T2 selects the latest of 36 months and names its comparison", async () => {
  await ready();
  const picker = screen.getByRole("combobox", { name: (n: string) => n === exploreMonthPickerCopy.label });
  expect(picker).toHaveValue("2026-10-01");
  expect(within(picker).getAllByRole("option")).toHaveLength(36);
  expect(screen.getByTestId("ex-track-compare").textContent).toBe(fill(copy.compare, { previous: monthLabel("2026-09-01") }));
});
it("T3 disables unpublished months and months before stored history", async () => {
  await ready();
  for (const [month, reason] of [["2026-07-01", "not_disclosed"], ["2026-05-01", "before_history_start"]] as const) {
    const option = screen.getByRole("option", { name: (n: string) => n === exploreMonthPickerCopy.notHeld(monthLabel(month), reason) });
    expect(option).toHaveValue(month);
    expect(option).toBeDisabled();
  }
});
it("T4 fetches the chosen held month and offers no enabled not-held month", async () => {
  await ready();
  const picker = screen.getByTestId("ex-month-picker");
  fireEvent.change(picker, { target: { value: "2026-09-01" } });
  await waitFor(() => expect(api.getHoldingsChanges).toHaveBeenLastCalledWith(ID, "2026-09-01", expect.any(AbortSignal)));
  expect(api.getHoldingsChanges).not.toHaveBeenCalledWith(ID, "2026-07-01", expect.any(AbortSignal));
  expect(within(picker).getAllByRole("option").filter(o => !(o as HTMLOptionElement).disabled).map(o => (o as HTMLOptionElement).value)).not.toContain("2026-07-01");
});
it("T5 states where the short stored history starts", async () => {
  await ready();
  expect(screen.getByTestId("ex-track-history-from").textContent).toBe(fill(copy.historyFrom, { month: monthLabel("2026-06-01") }));
});
it("T6 keeps count chips in order and shows renamed only above zero", async () => {
  await ready();
  const keys = ["new", "exited", "increased", "decreased", "unchanged"] as const;
  expect(screen.getAllByTestId("ex-track-count").map(el => [el.dataset.kind, el.textContent])).toEqual(keys.map(key => [key, fill(copy.countLabels[key], { n: changes().counts[key]! })]));
  cleanup();
  const value = structuredClone(changesGolden); value.counts.renamed = 2;
  vi.mocked(api.getHoldingsChanges).mockResolvedValue(checked(holdingsChangesSchema, value));
  await ready();
  expect(screen.getAllByTestId("ex-track-count").find(el => el.dataset.kind === "renamed")?.textContent).toBe(fill(copy.countLabels.renamed, { n: 2 }));
});
it("T7 formats every table cell including missing values and keeps API order", async () => {
  const table = await ready();
  expect(screen.getByText(copy.tableTitle)).toBeInTheDocument();
  expect(screen.getByTestId("ex-track-asof").textContent).toBe(fill(copy.asOf, { date: formatDate("2026-10-31") }));
  expect(within(table).getAllByRole("columnheader").map(el => el.textContent)).toEqual(Object.values(copy.columns));
  const rows = within(table).getAllByTestId("ex-track-row");
  expect(rows).toHaveLength(7);
  changes().rows.forEach((row, i) => {
    const cells = within(rows[i]).getAllByRole("cell");
    expect(cells[0]).toHaveTextContent(row.name);
    expect(cells[1].textContent).toBe(row.sector);
    expect(cells.slice(2, 6).map(el => el.textContent)).toEqual([
      formatPercent(row.weight, { digits: 2 }), formatPercent(row.previous, { digits: 2 }),
      formatPoints(row.change, { digits: 2 }), formatCompactCount(row.shares),
    ]);
  });
});
it("T8 passes each row kind through to its visible badge", async () => {
  await ready();
  screen.getAllByTestId("ex-track-row").forEach((row, i) => {
    expect(row).toHaveAttribute("data-kind", changes().rows[i].kind);
    expect(within(row).getByTestId("ex-track-badge")).toHaveAttribute("data-kind", changes().rows[i].kind);
  });
});
it("T9 marks only the two big moves with visible words", async () => {
  await ready();
  screen.getAllByTestId("ex-track-row").forEach((row, i) => {
    if (changes().rows[i].highlighted) {
      expect(row).toHaveAttribute("data-highlighted", "true");
      expect(within(row).getByTestId("ex-track-big-move").textContent).toBe(copy.bigMove);
    } else {
      expect(row).not.toHaveAttribute("data-highlighted", "true");
      expect(within(row).queryByTestId("ex-track-big-move")).not.toBeInTheDocument();
    }
  });
});
it("T10 reveals all twelve stocks after initially showing ten", async () => {
  const value = structuredClone(changesGolden);
  value.rows = Array.from({ length: 12 }, (_, i) => ({ ...value.rows[i % value.rows.length], key: `stock-${i}` }));
  vi.mocked(api.getHoldingsChanges).mockResolvedValue(checked(holdingsChangesSchema, value));
  await ready();
  expect(screen.getAllByTestId("ex-track-row")).toHaveLength(10);
  const button = screen.getByRole("button", { name: (n: string) => n === fill(copy.showAll, { n: 12 }) });
  expect(button).toBe(screen.getByTestId("ex-track-show-all"));
  fireEvent.click(button);
  expect(screen.getAllByTestId("ex-track-row")).toHaveLength(12);
  expect(screen.queryByTestId("ex-track-show-all")).not.toBeInTheDocument();
});
it("T11 formats four summary items and leaves a missing biggest increase as a dash", async () => {
  await ready();
  const items = screen.getAllByTestId("ex-track-summary-item");
  expect(items.map(el => el.dataset.key)).toEqual(["top5", "top10", "count", "biggest"]);
  const values = [formatPercent("24.6300", { digits: 1 }), formatPercent("26.1300", { digits: 1 }), "6", "Demo Motors"];
  items.forEach((item, i) => {
    expect(item).toHaveTextContent(Object.values(copy.summary)[i]); expect(item).toHaveTextContent(values[i]);
  });
  expect(items[3]).toHaveTextContent(fill(copy.biggestDelta, { delta: formatPoints("2.0500", { digits: 2 }) }));
  cleanup();
  const value = structuredClone(changesGolden) as HoldingsChanges; value.summary.biggest_increase = null;
  vi.mocked(api.getHoldingsChanges).mockResolvedValue(checked(holdingsChangesSchema, value));
  await ready();
  const biggest = screen.getAllByTestId("ex-track-summary-item").find(el => el.dataset.key === "biggest")!;
  expect(biggest).toHaveTextContent("—"); expect(biggest).not.toHaveTextContent("Demo Motors");
});
it("T12 labels stored history and leaves the main source unlabelled", async () => {
  await ready(); expect(screen.queryByTestId("ex-track-source")).not.toBeInTheDocument(); cleanup();
  const value = structuredClone(changesGolden); value.source = "history";
  vi.mocked(api.getHoldingsChanges).mockResolvedValue(checked(holdingsChangesSchema, value));
  await ready(); expect(screen.getByTestId("ex-track-source").textContent).toBe(copy.historySource);
});
it("T13 explains a first disclosure without comparison chips or invented zeroes", async () => {
  const value = structuredClone(changesGolden) as HoldingsChanges;
  value.comparison = null;
  for (const key of Object.keys(value.counts) as (keyof typeof value.counts)[]) value.counts[key] = null;
  value.rows.forEach(row => { row.previous = null; row.change = null; row.kind = "no_comparison"; row.highlighted = false; });
  vi.mocked(api.getHoldingsChanges).mockResolvedValue(checked(holdingsChangesSchema, value));
  await ready();
  expect(screen.queryByTestId("ex-track-count")).not.toBeInTheDocument();
  expect(screen.queryByTestId("ex-track-compare")).not.toBeInTheDocument();
  expect(screen.getByTestId("ex-track-no-comparison").textContent).toBe(copy.noComparison);
  for (const row of screen.getAllByTestId("ex-track-row")) expect(within(row).getAllByRole("cell").slice(3, 5).map(el => el.textContent)).toEqual(["—", "—"]);
});
it("T14 explains a gap to the nearest earlier held month", async () => {
  const value = structuredClone(changesGolden); value.comparison = { previous_month: "2026-08-01", gap_months: 1 };
  vi.mocked(api.getHoldingsChanges).mockResolvedValue(checked(holdingsChangesSchema, value));
  await ready();
  expect(screen.getByTestId("ex-track-compare").textContent).toBe(fill(copy.compareGap, { previous: monthLabel("2026-08-01") }));
});
it("T15 keeps the picker for a not-held payload and explains a missing month", async () => {
  for (const month of ["2026-07-01", undefined]) {
    vi.mocked(api.getHoldingsChanges).mockResolvedValue(unavailable("not_disclosed", month));
    mount();
    const reason = await screen.findByTestId("ex-track-unavailable");
    expect(reason.textContent).toBe(month ? fill(copy.monthNotHeld, { month: exploreMonthPickerCopy.notHeld(monthLabel(month), "not_disclosed") }) : copy.notHeldReasons.not_disclosed);
    expect(screen.getByTestId("ex-month-picker")).toBeInTheDocument();
    expect(screen.queryByTestId("ex-track-table")).not.toBeInTheDocument(); cleanup();
  }
});
it("T16 explains unavailable holdings without a picker or table", async () => {
  vi.mocked(api.getHoldingsMonths).mockResolvedValue(checked(holdingsMonthsSchema, unavailable("no_holdings")));
  mount(); const reason = await screen.findByTestId("ex-track-unavailable");
  expect(reason).toHaveTextContent(exploreCopy.states.holdingsUnavailable);
  expect(reason).toHaveTextContent(exploreCopy.states.sectionUnavailable);
  expect(screen.queryByTestId("ex-month-picker")).not.toBeInTheDocument();
  expect(screen.queryByTestId("ex-track-table")).not.toBeInTheDocument();
});
it("T17 explains why a fund without stocks has no stock changes", async () => {
  vi.mocked(api.getHoldingsChanges).mockResolvedValue(unavailable("no_equity_holdings"));
  mount(); expect((await screen.findByTestId("ex-track-unavailable")).textContent).toBe(copy.noEquity);
});
it("T18 isolates loading and either failure, retries both calls and refetches a new scheme", async () => {
  vi.mocked(api.getHoldingsMonths).mockImplementationOnce(() => new Promise(() => {}));
  const view = renderInShell(<><p data-testid="sibling">Sibling</p><HoldingsTracker schemeId={ID} /></>);
  expect(await screen.findByTestId("ex-track-loading")).toBeInTheDocument();
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-track-table")).not.toBeInTheDocument();
  expect(view.container.querySelector("figure")).toBeNull(); cleanup();
  for (const failing of ["getHoldingsMonths", "getHoldingsChanges"] as const) {
    vi.mocked(api.getHoldingsMonths).mockResolvedValue(months()); vi.mocked(api.getHoldingsChanges).mockResolvedValue(changes());
    vi.mocked(api[failing]).mockRejectedValueOnce(new ApiError(500, "x"));
    renderInShell(<><p data-testid="sibling">Sibling</p><HoldingsTracker schemeId={ID} /></>);
    const error = await screen.findByTestId("ex-track-error");
    expect(screen.getByTestId("sibling")).toBeInTheDocument();
    const m = vi.mocked(api.getHoldingsMonths).mock.calls.length, c = vi.mocked(api.getHoldingsChanges).mock.calls.length;
    fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
    await screen.findByTestId("ex-track-table");
    expect(api.getHoldingsMonths).toHaveBeenCalledTimes(m + 1); expect(api.getHoldingsChanges).toHaveBeenCalledTimes(c + 1); cleanup();
  }
  const next = mount(); await screen.findByTestId("ex-track-table");
  next.rerender(<HoldingsTracker schemeId={OTHER_ID} />);
  await waitFor(() => expect(api.getHoldingsMonths).toHaveBeenLastCalledWith(OTHER_ID, expect.any(AbortSignal)));
  await waitFor(() => expect(api.getHoldingsChanges).toHaveBeenLastCalledWith(OTHER_ID, undefined, expect.any(AbortSignal)));
});
it("shows neither scores nor ranks and gives every tone a textual sign", async () => {
  await ready(); const card = screen.getByTestId("ex-track-card");
  expect(card.textContent).not.toMatch(/\brank\b|\bscore\b/i);
  expect(card.querySelector('[data-testid^="ex-score-"]')).toBeNull();
  card.querySelectorAll("[data-tone]").forEach(el => expect(el.textContent).toMatch(/[+\-▲▼=≠]/));
});

it("stock_count_shows_current_and_exited", async () => {
  const value = changes();
  value.summary.stock_count = 6;
  value.counts.exited = 2;
  vi.mocked(api.getHoldingsChanges).mockResolvedValue(value);
  await ready();
  const countTile = screen.getAllByTestId("ex-track-summary-item").find(el => el.dataset.key === "count")!;
  expect(countTile).toHaveTextContent("6");
  expect(countTile).toHaveTextContent("2 exited");
});
