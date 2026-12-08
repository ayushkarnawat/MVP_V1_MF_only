import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { Route, Routes, useLocation } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { formatDate, formatPercent } from "@/lib/format";
import { paths } from "@/shell/nav/paths";
import { renderInShell } from "@/shell/testing";
import * as api from "./api";
import { exploreCopy, exploreListCopy, exploreStockCopy as copy } from "./exploreCopy";
import { formatCrore } from "./exploreFormat";
import golden from "./fixtures/stock_funds.json";
import StockFundsPage from "./StockFundsPage";
import { stockFundsSchema, type StockFundsResult } from "./types";

const ISIN = "INE0EX000001";
const fill = (template: string, values: Record<string, string>) => template.replace(/\{(\w+)\}/g, (_, key: string) => values[key]);

function fixture(change?: (value: StockFundsResult) => void): StockFundsResult {
  const value = structuredClone(golden) as StockFundsResult;
  change?.(value);
  expect(stockFundsSchema.check(value, "stock_funds")).toEqual([]);
  return value;
}

function LocationProbe() {
  const { pathname, search } = useLocation();
  return <output data-testid="probe">{pathname}{search}</output>;
}

function address() {
  return new URL(screen.getByTestId("probe").textContent ?? "", "https://example.test");
}

function renderPage(path = paths.explore.stock(ISIN)) {
  return renderInShell(<><Routes><Route path="/explore/stocks/:isin" element={<StockFundsPage />} /></Routes><LocationProbe /></>, { path });
}

beforeEach(() => { vi.spyOn(api, "getStockFunds").mockResolvedValue(fixture()); });
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

async function ready(value = fixture(), path = paths.explore.stock(ISIN)) {
  vi.mocked(api.getStockFunds).mockResolvedValue(value);
  const rendered = renderPage(path);
  await screen.findByTestId("ex-stock-table");
  return rendered;
}

it("shows the stock title breadcrumb basis and all eight columns in API order", async () => {
  await ready();
  const page = screen.getByTestId("ex-stock-page");
  expect(within(page).getAllByRole("heading", { level: 1 })).toHaveLength(1);
  expect(within(page).getByRole("heading", { level: 1, name: (n: string) => n === golden.stock_name })).toBe(screen.getByTestId("ex-stock-title"));
  expect(screen.getByTestId("ex-stock-crumb")).toHaveTextContent(copy.crumbRoot);
  expect(screen.getByTestId("ex-stock-crumb")).toHaveTextContent(golden.stock_name);
  expect(screen.getByTestId("ex-stock-subline").textContent).toBe(`${fill(copy.heldBy, { n: "4" })} · ${copy.basis}`);
  const plan = within(screen.getByTestId("ex-stock-plan"));
  expect(plan.getByRole("button", { name: (n: string) => n === exploreCopy.variant.direct })).toHaveAttribute("aria-pressed", "true");
  expect(plan.getByRole("button", { name: (n: string) => n === exploreCopy.variant.regular })).toHaveAttribute("aria-pressed", "false");
  const headers = within(screen.getByTestId("ex-stock-table")).getAllByRole("columnheader");
  expect(headers.map(node => node.textContent)).toEqual([copy.colFund, copy.colWeight, copy.col1y, copy.col3y, copy.col5y, copy.colCost, copy.colSize, copy.colAsOf]);
  for (const header of headers) {
    expect(header).toHaveAttribute("scope", "col");
    expect(within(header).queryByRole("button")).toBeNull();
  }
  expect(screen.queryAllByTestId(/^ex-table-sort-/)).toHaveLength(0);
  const rows = screen.getAllByTestId("ex-stock-row");
  expect(rows).toHaveLength(4);
  expect(rows.map(row => within(row).getByTestId("ex-stock-row-link").textContent)).toEqual(golden.rows.map(row => row.name));
  for (const [index, row] of rows.entries()) {
    const data = golden.rows[index];
    const cells = within(row).getAllByRole("cell");
    expect(cells).toHaveLength(8);
    const link = within(row).getByRole("link", { name: (n: string) => n === data.name });
    expect(link).toBe(within(row).getByTestId("ex-stock-row-link"));
    expect(link).toHaveAttribute("href", paths.explore.fund(data.scheme_id));
    expect(cells[0]).toHaveTextContent(data.amc_name);
    expect(within(cells[0]).getByTestId("scheme-logo")).toBeInTheDocument();
    expect(within(row).getByTestId("ex-stock-weight").textContent).toBe(formatPercent(data.weight, { digits: 2 }));
    expect(cells.slice(2, 6).map(cell => cell.textContent)).toEqual([
      formatPercent(data.ret_1y, { digits: 1 }), formatPercent(data.ret_3y, { digits: 1 }),
      formatPercent(data.ret_5y, { digits: 1 }), formatPercent(data.ter, { digits: 2 }),
    ]);
    // The golden stores 100 lakh: formatCrore itself accepts crore, so expect 1 crore.
    expect(data.aum).toBe("100.0000");
    expect(cells[6].textContent).toBe(formatCrore("1.000000"));
    expect(within(row).getByTestId("ex-stock-asof").textContent).toBe(formatDate(data.holdings_as_of));
  }
  expect(screen.getByTestId("ex-stock-asof-line").textContent).toBe(fill(exploreCopy.states.holdingsAsOf, { date: formatDate("2026-10-31") }));
  expect(screen.getByTestId("ex-stock-footnote").textContent).toBe(fill(copy.footnote, { plan: exploreCopy.variant.direct, date: formatDate("2026-12-07") }));
  expect(screen.getByTestId("ex-stock-caveat").textContent).toBe(exploreCopy.disclosureCaveat);
  expect(page).toHaveTextContent(copy.basis);
});

it("shows the held badge on the held fund row only", async () => {
  await ready();
  const rows = screen.getAllByTestId("ex-stock-row");
  rows.forEach((row, index) => {
    const badges = within(row).queryAllByTestId("ex-held-badge");
    expect(badges).toHaveLength(golden.rows[index].held ? 1 : 0);
    if (badges.length) expect(badges[0].textContent).toBe(exploreCopy.heldBadge);
  });
  expect(screen.getAllByTestId("ex-held-badge")).toHaveLength(1);
});

it("switches to Regular in the address refetches and names that plan in the footnote", async () => {
  await ready();
  vi.mocked(api.getStockFunds).mockResolvedValue(fixture(value => {
    value.plan = "regular";
    value.rows.forEach(row => { row.plan_type = "regular"; });
  }));
  fireEvent.click(within(screen.getByTestId("ex-stock-plan")).getByRole("button", { name: (n: string) => n === exploreCopy.variant.regular }));
  await waitFor(() => expect(api.getStockFunds).toHaveBeenLastCalledWith(ISIN, { plan: "regular", page: 1, size: 25 }, expect.any(AbortSignal)));
  expect(address().searchParams.get("plan")).toBe("regular");
  expect(address().searchParams.has("page")).toBe(false);
  await waitFor(() => expect(screen.getByTestId("ex-stock-footnote").textContent).toBe(fill(copy.footnote, { plan: exploreCopy.variant.regular, date: formatDate("2026-12-07") })));
  expect(screen.getByTestId("ex-stock-subline")).toHaveTextContent(copy.basis);
  fireEvent.click(within(screen.getByTestId("ex-stock-plan")).getByRole("button", { name: (n: string) => n === exploreCopy.variant.direct }));
  await waitFor(() => expect(api.getStockFunds).toHaveBeenLastCalledWith(ISIN, { plan: "direct", page: 1, size: 25 }, expect.any(AbortSignal)));
  expect(address().searchParams.has("plan")).toBe(false);
  expect(address().searchParams.has("page")).toBe(false);
});

it("pages through sixty funds and resets the page when the plan changes", async () => {
  vi.mocked(api.getStockFunds).mockImplementation(async (_isin, query) => fixture(value => {
    value.total = 60;
    value.page = query?.page ?? 1;
    value.plan = query?.plan ?? "direct";
    value.rows.forEach(row => { row.plan_type = value.plan; });
  }));
  renderPage();
  expect((await screen.findByTestId("ex-pagination-status")).textContent).toBe(exploreListCopy.pageOf(1, 3));
  fireEvent.click(screen.getByTestId("ex-pagination-next"));
  await waitFor(() => expect(api.getStockFunds).toHaveBeenLastCalledWith(ISIN, { plan: "direct", page: 2, size: 25 }, expect.any(AbortSignal)));
  expect(address().searchParams.get("page")).toBe("2");
  expect(address().searchParams.has("plan")).toBe(false);
  await waitFor(() => expect(screen.getByTestId("ex-pagination-status").textContent).toBe(exploreListCopy.pageOf(2, 3)));
  fireEvent.click(within(screen.getByTestId("ex-stock-plan")).getByRole("button", { name: (n: string) => n === exploreCopy.variant.regular }));
  await waitFor(() => expect(api.getStockFunds).toHaveBeenLastCalledWith(ISIN, { plan: "regular", page: 1, size: 25 }, expect.any(AbortSignal)));
  expect(address().searchParams.has("page")).toBe(false);
  expect(address().searchParams.get("plan")).toBe("regular");
  await waitFor(() => expect(screen.getByTestId("ex-pagination-status").textContent).toBe(exploreListCopy.pageOf(1, 3)));
});

it("shows the payload ISIN and unknown stock empty state without a table subline or pager", async () => {
  const value = fixture(value => { value.rows = []; value.total = 0; value.as_of = null; value.stock_name = null; value.reason = "unknown_isin"; });
  vi.mocked(api.getStockFunds).mockResolvedValue(value);
  renderPage();
  const empty = await screen.findByTestId("ex-stock-empty");
  expect(screen.getByRole("heading", { level: 1, name: (n: string) => n === value.isin })).toBeInTheDocument();
  expect(within(empty).getByRole("heading", { name: (n: string) => n === copy.notFoundTitle })).toBeInTheDocument();
  expect(empty).toHaveTextContent(copy.notFoundDescription);
  expect(screen.queryByTestId("ex-stock-table")).toBeNull();
  expect(screen.queryByTestId("ex-stock-subline")).toBeNull();
  expect(screen.queryByTestId("ex-stock-pagination")).toBeNull();
  expect(screen.queryByTestId("ex-pagination")).toBeNull();
});

it("shows a known stock name and no published holdings empty state", async () => {
  vi.mocked(api.getStockFunds).mockResolvedValue(fixture(value => { value.rows = []; value.total = 0; value.as_of = null; value.stock_name = "Example Stock Z"; value.reason = "no_published_holdings"; }));
  renderPage();
  const empty = await screen.findByTestId("ex-stock-empty");
  expect(screen.getByRole("heading", { level: 1, name: (n: string) => n === "Example Stock Z" })).toBeInTheDocument();
  expect(within(empty).getByRole("heading", { name: (n: string) => n === copy.noHoldingsTitle })).toBeInTheDocument();
  expect(empty).toHaveTextContent(copy.noHoldingsDescription);
  expect(screen.queryByTestId("ex-stock-table")).toBeNull();
  expect(screen.queryByTestId("ex-stock-subline")).toBeNull();
  expect(screen.queryByTestId("ex-pagination")).toBeNull();
});

it("keeps the route ISIN header and breadcrumb present while the table region loads", () => {
  vi.mocked(api.getStockFunds).mockReturnValue(new Promise(() => {}));
  renderPage();
  expect(screen.getByRole("heading", { level: 1, name: (n: string) => n === ISIN })).toBeInTheDocument();
  expect(screen.getByTestId("ex-stock-crumb")).toHaveTextContent(copy.crumbRoot);
  expect(screen.getByTestId("ex-stock-crumb")).toHaveTextContent(ISIN);
  expect(within(screen.getByTestId("ex-stock-loading")).getByRole("status")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-stock-table")).toBeNull();
});

it("keeps the header on failure and retries only the failed lookup", async () => {
  vi.mocked(api.getStockFunds).mockRejectedValue(new ApiError(500, "x"));
  renderPage();
  const error = await screen.findByTestId("ex-stock-error");
  expect(error.matches('[role="alert"]') ? error : within(error).getByRole("alert")).toBeInTheDocument();
  expect(screen.getByRole("heading", { level: 1, name: (n: string) => n === ISIN })).toBeInTheDocument();
  expect(screen.getByTestId("ex-stock-crumb")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-stock-table")).toBeNull();
  const before = vi.mocked(api.getStockFunds).mock.calls.length;
  vi.mocked(api.getStockFunds).mockResolvedValue(fixture());
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" }));
  await screen.findByTestId("ex-stock-table");
  expect(api.getStockFunds).toHaveBeenCalledTimes(before + 1);
});

it("requests the exact default options with a signal and without member scope", async () => {
  await ready();
  const call = vi.mocked(api.getStockFunds).mock.calls[0];
  expect(call[0]).toBe(ISIN);
  expect(call[1]).toEqual({ plan: "direct", page: 1, size: 25 });
  expect(call[1]).not.toHaveProperty("scope");
  expect(call[2]).toBeInstanceOf(AbortSignal);
  expect(address().searchParams.has("plan")).toBe(false);
  expect(address().searchParams.has("page")).toBe(false);
});

it("passes a lowercase route ISIN exactly as typed", async () => {
  await ready(fixture(), paths.explore.stock("ine0ex000001"));
  expect(vi.mocked(api.getStockFunds).mock.calls[0][0]).toBe("ine0ex000001");
});

it("reads page two from the initial address", async () => {
  await ready(fixture(value => { value.total = 60; value.page = 2; }), `${paths.explore.stock(ISIN)}?page=2`);
  expect(vi.mocked(api.getStockFunds).mock.calls[0][1]).toEqual({ plan: "direct", page: 2, size: 25 });
  expect(screen.getByTestId("ex-pagination-status").textContent).toBe(exploreListCopy.pageOf(2, 3));
});

it("reads an unknown plan as Direct", async () => {
  await ready(fixture(), `${paths.explore.stock(ISIN)}?plan=other`);
  expect(vi.mocked(api.getStockFunds).mock.calls[0][1]).toEqual({ plan: "direct", page: 1, size: 25 });
  expect(within(screen.getByTestId("ex-stock-plan")).getByRole("button", { name: (n: string) => n === exploreCopy.variant.direct })).toHaveAttribute("aria-pressed", "true");
});

it("reads Regular from the initial address", async () => {
  await ready(fixture(value => { value.plan = "regular"; value.rows.forEach(row => { row.plan_type = "regular"; }); }), `${paths.explore.stock(ISIN)}?plan=regular`);
  expect(vi.mocked(api.getStockFunds).mock.calls[0][1]).toEqual({ plan: "regular", page: 1, size: 25 });
  expect(screen.getByTestId("ex-stock-footnote").textContent).toBe(fill(copy.footnote, { plan: exploreCopy.variant.regular, date: formatDate("2026-12-07") }));
});

it("renders dashes rather than zeroes for all five missing figures", async () => {
  await ready(fixture(value => { Object.assign(value.rows[0], { ret_1y: null, ret_3y: null, ret_5y: null, ter: null, aum: null }); }));
  const cells = within(screen.getAllByTestId("ex-stock-row")[0]).getAllByRole("cell");
  for (const cell of cells.slice(2, 7)) {
    expect(cell.textContent).toBe("—");
    expect(cell).not.toHaveTextContent("0");
  }
});

it("converts lakh to crore before formatting fund size", async () => {
  await ready(fixture(value => { value.rows[0].aum = "9812000.0000"; }));
  expect(within(screen.getAllByTestId("ex-stock-row")[0]).getAllByRole("cell")[6].textContent).toBe(formatCrore("98120.000000"));
});

it("uses the singular held by sentence for one matching fund", async () => {
  await ready(fixture(value => { value.rows = value.rows.slice(0, 1); value.total = 1; }));
  expect(screen.getByTestId("ex-stock-subline").textContent).toBe(`${copy.heldByOne} · ${copy.basis}`);
});

it("leaves ranks scores risk search hidden-member details and advice out of the page", async () => {
  const rendered = await ready();
  const baselineText = screen.getByTestId("ex-stock-page").textContent;
  const baselineElements = screen.getByTestId("ex-stock-page").querySelectorAll("*").length;
  rendered.unmount();
  await ready(fixture(value => { value.rows[0].held_by_other_members = ["00000000-0000-0000-0000-000000000201"]; }));
  const page = screen.getByTestId("ex-stock-page");
  expect(page.textContent).toBe(baselineText);
  expect(page.querySelectorAll("*")).toHaveLength(baselineElements);
  expect(within(page).queryByRole("columnheader", { name: /rank|score|risk/i })).toBeNull();
  expect(screen.queryByTestId("ex-stock-col-rank")).toBeNull();
  expect(within(page).queryByRole("searchbox")).toBeNull();
  expect(within(page).queryByRole("textbox")).toBeNull();
  expect(page).not.toHaveTextContent(/Hide funds I hold|\b(best|recommended|buy)\b/i);
  expect(page).not.toHaveTextContent("00000000-0000-0000-0000-000000000201");
  expect(page.querySelector('[data-testid*="held-by-other"], [data-testid*="held_by_other"]')).toBeNull();
  expect(screen.getAllByTestId("ex-held-badge")).toHaveLength(1);
});
it("falls back to page 1 for a page above the API limit", async () => {
  await ready(fixture(), `${paths.explore.stock(ISIN)}?page=10001`);
  expect(vi.mocked(api.getStockFunds).mock.calls[0][1]).toMatchObject({ page: 1 });
});
it("passes the member id as scope in member view", async () => {
  const { ScopeContext } = await import("@/shell/scope/ScopeContext");
  vi.mocked(api.getStockFunds).mockResolvedValue(fixture());
  renderInShell(<ScopeContext.Provider value={{ viewMode: "member", memberId: "m-1" } as never}><Routes><Route path="/explore/stocks/:isin" element={<StockFundsPage />} /></Routes></ScopeContext.Provider>, { path: paths.explore.stock(ISIN) });
  await screen.findByTestId("ex-stock-table");
  expect(vi.mocked(api.getStockFunds).mock.calls[0][1]).toMatchObject({ scope: "m-1" });
});
