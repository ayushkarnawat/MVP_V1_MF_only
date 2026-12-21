import type { ReactNode } from "react";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { Route, Routes } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatDate, formatPercent } from "@/lib/format";
import { renderInShell } from "@/shell/testing";
import * as api from "../api";
import { ExploreFundPage } from "../ExploreFundPage";
import { exploreScenarioCopy as copy } from "../exploreCopy";
import golden from "../fixtures/scenarios.json";
import { scenariosSchema, type ScenarioResult } from "../types";
import * as section from "../useExploreSection";
import { ScenarioTable } from "./ScenarioTable";

vi.mock("@/features/individual-fund/FundPageFrame", () => ({
  FundPageFrame: ({ children }: { children: (ctx: { summary: object }) => ReactNode }) => children({ summary: {} }),
}));
// Expose the mount point only in this harness; production readiness stays with X4.
vi.mock("../fundTabs", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../fundTabs")>();
  return { ...actual, fundTabs: actual.fundTabs.map(tab => tab.key === "performance" ? { ...tab, ready: true } : tab) };
});

const ID = "00000000-0000-0000-0000-000000000064";
const fill = (template: string, values: Record<string, string>) => template.replace(/\{(\w+)\}/g, (_, key: string) => values[key]);

function fixture(change?: (value: ScenarioResult) => void): ScenarioResult {
  const value = structuredClone(golden) as ScenarioResult;
  change?.(value);
  expect(scenariosSchema.check(value, "scenarios")).toEqual([]);
  return value;
}

beforeEach(() => { vi.spyOn(api, "getFundScenarios").mockResolvedValue(fixture()); });
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

async function ready(value = fixture()) {
  vi.mocked(api.getFundScenarios).mockResolvedValue(value);
  const rendered = renderInShell(<ScenarioTable schemeId={ID} />);
  await screen.findByTestId("ex-scen-table");
  return rendered;
}

it("shows the stored date six events in API order and the two column table", async () => {
  await ready();
  expect(screen.getByRole("heading", { level: 3, name: (n: string) => n === copy.title })).toBe(screen.getByTestId("ex-scen-title"));
  expect(screen.getByTestId("ex-scen-sub").textContent).toBe(fill(copy.storedOn, { date: formatDate(golden.computed_at.slice(0, 10)) }));
  const table = screen.getByRole("table", { name: (n: string) => n === copy.title });
  expect(table).toBe(screen.getByTestId("ex-scen-table"));
  const headers = within(table).getAllByRole("columnheader");
  expect(headers.map(node => node.textContent)).toEqual([copy.colScenario, copy.colReturn]);
  for (const header of headers) expect(header).toHaveAttribute("scope", "col");
  const rows = screen.getAllByTestId("ex-scen-row");
  expect(rows).toHaveLength(6);
  expect(rows.map(row => within(row).getByTestId("ex-scen-name").textContent)).toEqual(golden.rows.map(row => row.name));
  rows.forEach((row, index) => expect(row).toHaveAttribute("data-status", golden.rows[index].status));
  expect(screen.getByTestId("ex-scen-footnote").textContent).toBe(copy.footnote);
  expect(screen.getByTestId("ex-scen-block")).not.toHaveTextContent(/\b(best|worst|recommended|forecast|expected)\b/i);
});

it("shows the fund's own signed result and fixed event period", async () => {
  await ready();
  const row = within(screen.getAllByTestId("ex-scen-row")[0]);
  expect(row.getByTestId("ex-scen-period").textContent).toBe(fill(copy.period, { start: formatDate("2020-01-20"), end: formatDate("2020-03-31") }));
  expect(row.getByTestId("ex-scen-value").textContent).toBe(formatPercent("-23.45", { digits: 2, signed: true }));
  expect(row.queryByTestId("ex-scen-chip-estimate")).toBeNull();
  expect(row.queryByTestId("ex-scen-note")).toBeNull();
});

it("shows the ongoing period and positive signed result", async () => {
  await ready();
  const row = within(screen.getAllByTestId("ex-scen-row")[1]);
  expect(row.getByTestId("ex-scen-period").textContent).toBe(fill(copy.ongoingFrom, { start: formatDate("2024-01-01") }));
  expect(row.getByTestId("ex-scen-value").textContent).toBe(formatPercent("12.30", { digits: 2, signed: true }));
});

it("shows an estimate figure chip and its comparable group only on the estimated row", async () => {
  await ready();
  const row = within(screen.getAllByTestId("ex-scen-row")[3]);
  expect(row.getByTestId("ex-scen-value").textContent).toBe(formatPercent("40.00", { digits: 2, signed: true }));
  expect(row.getByTestId("ex-scen-chip-estimate").textContent).toBe(copy.estimateChip);
  expect(row.getByTestId("ex-scen-note").textContent).toBe(fill(copy.estimatedFrom, { group: "Equity" }));
  expect(screen.getAllByTestId("ex-scen-chip-estimate")).toHaveLength(1);
});

it("shows no data for both unavailable rows without exposing their proxy basis", async () => {
  await ready();
  for (const index of [2, 4]) {
    const row = within(screen.getAllByTestId("ex-scen-row")[index]);
    expect(row.getByTestId("ex-scen-value").textContent).toBe("—");
    expect(row.getByTestId("ex-scen-note").textContent).toBe(copy.noData);
    expect(row.getByTestId("ex-scen-period").textContent).toBe(fill(copy.period, { start: formatDate(golden.rows[index].start_date), end: formatDate(golden.rows[index].end_date) }));
    expect(row.queryByTestId("ex-scen-chip-estimate")).toBeNull();
  }
  expect(screen.getByTestId("ex-scen-block")).not.toHaveTextContent("no_comparable_data");
});

it("shows the did not exist reason and never presents its stand-in as an estimate", async () => {
  await ready();
  const element = screen.getAllByTestId("ex-scen-row")[5];
  const row = within(element);
  expect(row.getByTestId("ex-scen-value").textContent).toBe("—");
  expect(row.getByTestId("ex-scen-note").textContent).toBe(copy.notExisting);
  expect(row.queryByTestId("ex-scen-chip-estimate")).toBeNull();
  expect(element).not.toHaveTextContent(/category_average|Flexi Cap|Estimated/);
});

it("omits the stored date line when no stored date exists", async () => {
  await ready(fixture(value => { value.computed_at = null; }));
  expect(screen.queryByTestId("ex-scen-sub")).toBeNull();
});

it("renders nothing when there are no stored rows", async () => {
  vi.mocked(api.getFundScenarios).mockResolvedValue(fixture(value => { value.rows = []; }));
  const { container } = renderInShell(<ScenarioTable schemeId={ID} />);
  await waitFor(() => expect(container).toBeEmptyDOMElement());
  expect(screen.queryByTestId("ex-scen-block")).toBeNull();
});

it("keeps loading inside the card and leaves its sibling present", () => {
  vi.mocked(api.getFundScenarios).mockReturnValue(new Promise(() => {}));
  renderInShell(<><ScenarioTable schemeId={ID} /><p data-testid="sibling" /></>);
  const block = screen.getByTestId("ex-scen-block");
  expect(within(within(block).getByTestId("ex-scen-loading")).getByRole("status")).toBeInTheDocument();
  expect(within(block).queryByRole("table")).toBeNull();
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
});

it("keeps failure inside the card and retries without removing its sibling", async () => {
  vi.mocked(api.getFundScenarios).mockRejectedValue(new ApiError(500, "x"));
  renderInShell(<><ScenarioTable schemeId={ID} /><p data-testid="sibling" /></>);
  const error = await screen.findByTestId("ex-scen-error");
  expect(screen.getByTestId("ex-scen-block")).toContainElement(error);
  expect(error.matches('[role="alert"]') ? error : within(error).getByRole("alert")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-scen-table")).toBeNull();
  const before = vi.mocked(api.getFundScenarios).mock.calls.length;
  vi.mocked(api.getFundScenarios).mockResolvedValue(fixture());
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
  await screen.findByTestId("ex-scen-table");
  expect(api.getFundScenarios).toHaveBeenCalledTimes(before + 1);
  expect(screen.getByTestId("sibling")).toBeInTheDocument();
});

it("passes the scheme id and cancellation signal and refetches for a different scheme", async () => {
  const rendered = await ready();
  const calls = vi.mocked(api.getFundScenarios).mock.calls;
  expect(calls[0][0]).toBe(ID);
  expect(calls[0][1]).toBeInstanceOf(AbortSignal);
  const next = "00000000-0000-0000-0000-000000000065";
  vi.mocked(api.getFundScenarios).mockResolvedValue(fixture(value => { value.scheme_id = next; }));
  rendered.rerender(<ScenarioTable schemeId={next} />);
  await waitFor(() => expect(api.getFundScenarios).toHaveBeenLastCalledWith(next, expect.any(AbortSignal)));
});

it("keeps every unavailable value a dash and all figures neutral regardless of sign", async () => {
  await ready();
  const rows = screen.getAllByTestId("ex-scen-row");
  for (const [index, row] of rows.entries()) {
    const value = within(row).getByTestId("ex-scen-value");
    for (const node of [value, ...value.querySelectorAll<HTMLElement>("*")]) {
      expect(node.style.color).toBe("");
      expect(node.className).not.toMatch(/pos|neg/i);
    }
    if (golden.rows[index].status === "unavailable") {
      expect(value.textContent).toBe("—");
      expect(value).not.toHaveTextContent("0");
    }
  }
});

it.each([
  ["asset_class_average:Debt", "Debt"],
  ["category_average:Flexi Cap: Direct", "Flexi Cap: Direct"],
  [null, null],
  ["mystery", null],
] as const)("explains the estimated proxy basis %s", async (basis, group) => {
  await ready(fixture(value => { value.rows[3].proxy_basis = basis; }));
  expect(within(screen.getAllByTestId("ex-scen-row")[3]).getByTestId("ex-scen-note").textContent)
    .toBe(group === null ? copy.estimatedGeneric : fill(copy.estimatedFrom, { group }));
});

it("omits the period when the start date is absent", async () => {
  await ready(fixture(value => { value.rows[0].start_date = null; }));
  expect(within(screen.getAllByTestId("ex-scen-row")[0]).queryByTestId("ex-scen-period")).toBeNull();
});

it("never shows a stored stand-in figure for an unavailable fund", async () => {
  await ready(fixture(value => { value.rows[5].pct = "25.00"; }));
  const row = within(screen.getAllByTestId("ex-scen-row")[5]);
  expect(row.getByTestId("ex-scen-value").textContent).toBe("—");
  expect(row.getByTestId("ex-scen-note").textContent).toBe(copy.notExisting);
  expect(row.queryByTestId("ex-scen-chip-estimate")).toBeNull();
});

it("mounts scenarios after Growth and Returns in the Performance panel independently of tab visibility", async () => {
  vi.spyOn(section, "useExploreSection").mockReturnValue({ status: "loading", data: null, error: null, reason: null, retry: vi.fn() });
  const { container } = renderInShell(<Routes><Route path="/explore/funds/:schemeId" element={<ExploreFundPage />} /></Routes>, { path: `/explore/funds/${ID}` });
  const block = await screen.findByTestId("ex-scen-block");
  const panel = container.querySelector("#ex-fund-panel-performance");
  expect(panel).not.toBeNull();
  expect(panel).toContainElement(block);
  // Owner decision 14 (mockup S14): Growth and Returns sit above the scenarios.
  const returns = panel?.querySelector('[data-testid^="ex-perf-returns"]');
  expect(returns).not.toBeNull();
  expect(returns!.compareDocumentPosition(block) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(api.getFundScenarios).toHaveBeenCalledWith(ID, expect.any(AbortSignal));
});
