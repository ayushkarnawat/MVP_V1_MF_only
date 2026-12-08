import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { Route, Routes, useLocation } from "react-router";
import { renderInShell } from "@/shell/testing";
import { ApiError, invalidateApiCache } from "@/lib/apiClient";
import * as session from "../auth/session";
import * as api from "./api";
import ScreenerPage from "./ScreenerPage";
import { exploreCopy, exploreListCopy, exploreScreenerCopy as filters, exploreScreenerPageCopy as copy } from "./exploreCopy";
import { formatPercent } from "@/lib/format";
import { formatCrore, formatDate } from "./exploreFormat";
import golden from "./fixtures/screener.json";
import ranked from "./fixtures/screener_ranked.json";
import empty from "./fixtures/screener_empty.json";
import categories from "./fixtures/categories.json";
import amcs from "./fixtures/amcs.json";
import { screenerSchema, type AmcDirectory, type CategoriesResult, type ScreenerQuery, type ScreenerResult } from "./types";
import { EmptyFilterResult } from "./components/EmptyFilterResult";
import { useNavigate } from "react-router";
import { ListStaleNotice } from "./components/ListStaleNotice";
import { ScoreChip } from "./components/ScoreChip";

const fill = (template: string, values: Record<string, string>) => template.replace(/\{(\w+)\}/g, (_, key: string) => values[key]);
const defaults: ScreenerQuery = { plan: "direct", sort: "ret_3y", dir: "desc", page: 1, size: 25 };
function LocationProbe() { const { pathname, search } = useLocation(); return <output data-testid="probe">{pathname + search}</output>; }
function params() { return new URLSearchParams(screen.getByTestId("probe").textContent?.split("?")[1] ?? ""); }
function NewScoreQuery() {
  const navigate = useNavigate();
  return <button onClick={() => navigate("?category=large_cap&sort=score")}>{copy.sortLabels.score}</button>;
}
function renderPage(search = "?category=flexi_cap&cost_max=1.0") {
  const view = renderInShell(<><Routes><Route path="/explore/screener" element={<ScreenerPage />} /></Routes><LocationProbe /></>, { path: `/explore/screener${search}` });
  for (const name of ["Hide funds I hold", "Require complete data"]) {
    expect(screen.queryByText(name)).toBeNull();
    for (const role of ["switch", "checkbox"]) expect(screen.queryByRole(role, { name: (n: string) => n === name })).toBeNull();
  }
  return view;
}
function answer(data: ScreenerResult) { expect(screenerSchema.check(data, "data")).toEqual([]); vi.mocked(api.getScreener).mockResolvedValue(data); }
async function ready() { await screen.findByTestId("ex-screen-table"); }
async function request(query: ScreenerQuery) { await waitFor(() => expect(vi.mocked(api.getScreener).mock.calls.at(-1)?.[0]).toEqual(query), { timeout: 1500 }); }
function many(page = 1): ScreenerResult {
  const data = structuredClone(golden) as ScreenerResult;
  data.rows = Array.from({ length: 25 }, (_, i) => ({ ...data.rows[i % 2], scheme_id: `00000000-0000-0000-0000-${String(page * 25 + i).padStart(12, "0")}` }));
  return { ...data, total: 112, page, size: 25 };
}
beforeEach(() => {
  vi.spyOn(api, "getScreener").mockResolvedValue(golden as ScreenerResult);
  vi.spyOn(api, "getCategories").mockResolvedValue(categories as CategoriesResult);
  vi.spyOn(api, "getAmcs").mockResolvedValue(amcs as AmcDirectory);
});
afterEach(() => {
  if (vi.isMockFunction(api.getScreener)) for (const [query] of vi.mocked(api.getScreener).mock.calls) {
    expect(query?.size).toBe(25); expect(query).not.toHaveProperty("scope");
  }
  vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); invalidateApiCache(); });

it("shows the default title filters chips and API row order with hidden regions absent", async () => {
  expect([EmptyFilterResult, ListStaleNotice, ScoreChip].every(Boolean)).toBe(true);
  renderPage(); await ready();
  expect(screen.getByTestId("ex-screen-title")).toHaveTextContent(copy.title);
  expect(screen.getByTestId("ex-screen-subtitle")).toHaveTextContent(copy.subline);
  expect(screen.getByTestId("ex-screen-filters")).toBeVisible();
  expect(screen.getByTestId("ex-screen-count")).toHaveTextContent(fill(copy.matchCount, { n: "2" }));
  expect(screen.getAllByTestId("ex-screen-row-link").map(link => link.textContent)).toEqual(golden.rows.map(row => row.name));
  expect(screen.getAllByTestId("ex-screen-chip")).toHaveLength(2);
  expect(screen.getByTestId("ex-screen-chips")).toHaveTextContent(fill(copy.chipCost, { x: formatPercent("1.0", { digits: 1 }).replace("%", "") }));
  for (const id of ["ex-screen-col-risk", "ex-screen-col-score", "ex-score-chip"]) expect(screen.queryByTestId(id)).toBeNull();
  const select = screen.getByLabelText(fill(copy.sortLabel, { column: copy.sortLabels.ret_3y }));
  expect(within(select).getAllByRole("option").map(option => option.textContent)).toEqual(Object.values(copy.sortLabels).slice(0, 6));
  expect(within(select).queryByRole("option", { name: (n: string) => n === copy.sortLabels.score })).toBeNull();
  for (const name of ["Hide funds I hold", "Require complete data"]) expect(screen.queryByRole("switch", { name: (n: string) => n === name })).toBeNull();
  await request({ ...defaults, category: "flexi_cap", cost_max: "1.0" });
});
it("shows the first 25 of 112 and the foundation page count", async () => {
  answer(many()); renderPage(); await ready();
  expect(screen.getByTestId("ex-screen-showing")).toHaveTextContent(fill(copy.showing, { from: "1", to: "25", total: "112" }));
  expect(screen.getByTestId("ex-pagination-status")).toHaveTextContent(exploreListCopy.pageOf(1, 5));
});
it("moves an out-of-range page to the last page without contradictory showing text", async () => {
  const pastEnd = { ...many(9), total: 30, rows: [] };
  const lastPage = { ...many(2), total: 30, rows: many(2).rows.slice(0, 5) };
  vi.mocked(api.getScreener).mockResolvedValueOnce(pastEnd).mockResolvedValue(lastPage);
  renderPage("?category=flexi_cap&cost_max=1.0&page=9");
  const invalid = fill(copy.showing, { from: "201", to: "200", total: "30" });
  const seen: string[] = [];
  const observer = new MutationObserver(records => {
    seen.push(document.body.textContent ?? "");
    for (const record of records) for (const node of record.addedNodes) seen.push(node.textContent ?? "");
  });
  observer.observe(document.body, { childList: true, subtree: true, characterData: true });
  try {
    await request({ ...defaults, category: "flexi_cap", cost_max: "1.0", page: 2 });
    await waitFor(() => expect(screen.getByTestId("ex-screen-showing")).toHaveTextContent(fill(copy.showing, { from: "26", to: "30", total: "30" })));
    expect(params().get("page")).toBe("2");
    expect(seen.every(text => !text.includes(invalid))).toBe(true);
  } finally { observer.disconnect(); }
});
it("changes page while keeping every filter and the address", async () => {
  answer(many()); vi.mocked(api.getScreener).mockResolvedValueOnce(many()).mockResolvedValue(many(2));
  renderPage(); await ready(); fireEvent.click(screen.getByTestId("ex-pagination-next"));
  await request({ ...defaults, category: "flexi_cap", cost_max: "1.0", page: 2 });
  await waitFor(() => expect(screen.getByTestId("ex-screen-showing")).toHaveTextContent(fill(copy.showing, { from: "26", to: "50", total: "112" })));
  expect(Object.fromEntries(params())).toEqual({ category: "flexi_cap", cost_max: "1.0", page: "2" });
});
it("keeps typed size cost return and history values in the request and chips", async () => {
  renderPage("?size_min=1000&cost_max=1.0&ret3y_min=15&history_min=3"); await ready();
  await request({ ...defaults, size_min: "1000", cost_max: "1.0", ret3y_min: "15", history_min: 3 });
  const chips = screen.getByTestId("ex-screen-chips");
  expect(chips).toHaveTextContent(fill(copy.chipSize, { x: formatCrore("1000") }));
  expect(chips).toHaveTextContent(fill(copy.chipReturn, { x: formatPercent("15", { digits: 0 }).replace("%", "") }));
  expect(chips).toHaveTextContent(fill(copy.chipHistory, { label: filters.historyValue(3) }));
});
it("resets the page when a filter changes and omits address defaults", async () => {
  renderPage("?category=flexi_cap&cost_max=1.0&page=2"); await ready();
  fireEvent.change(screen.getByTestId("ex-screen-filter-category"), { target: { value: "" } });
  await request({ ...defaults, cost_max: "1.0" });
  expect(Object.fromEntries(params())).toEqual({ cost_max: "1.0" });
});
it("removes a chip resets the page and retains the other filter", async () => {
  renderPage("?category=flexi_cap&cost_max=1.0&page=2"); await ready();
  fireEvent.click(screen.getAllByTestId("ex-screen-chip-remove")[0]);
  await request({ ...defaults, cost_max: "1.0" });
  expect(Object.fromEntries(params())).toEqual({ cost_max: "1.0" });
});
it("sorts cost ascending and resets the page through the select", async () => {
  renderPage("?category=flexi_cap&page=2"); await ready();
  fireEvent.change(screen.getByTestId("ex-screen-sort"), { target: { value: "cost" } });
  await request({ ...defaults, category: "flexi_cap", sort: "cost", dir: "asc" });
  expect(Object.fromEntries(params())).toEqual({ category: "flexi_cap", sort: "cost", dir: "asc" });
});
it("sorts a return header descending then ascending with aria sort", async () => {
  renderPage("?sort=name&dir=asc"); await ready();
  const header = () => screen.getByRole("button", { name: (n: string) => n === copy.col3y });
  fireEvent.click(header()); await request(defaults);
  expect(header().closest("th")).toHaveAttribute("aria-sort", "descending");
  fireEvent.click(header()); await request({ ...defaults, dir: "asc" });
  expect(header().closest("th")).toHaveAttribute("aria-sort", "ascending");
});
it("shows a held badge on the held fund only", async () => {
  const data = structuredClone(golden) as ScreenerResult; data.rows[0].held = true; answer(data);
  renderPage(); await ready();
  expect(screen.getAllByTestId("ex-held-badge")).toHaveLength(1);
  expect(within(screen.getAllByTestId("ex-screen-row")[0]).getByText(exploreCopy.heldBadge)).toBeVisible();
});
it("shows a dash for a missing three year return", async () => {
  const data = structuredClone(golden) as ScreenerResult; data.rows[0].ret_3y = null; answer(data);
  renderPage(); await ready();
  expect(within(screen.getAllByTestId("ex-screen-row")[0]).getAllByRole("cell")[2]).toHaveTextContent(/^—$/);
});
it("shows ranked Scores and their sort option while Risk waits on X3-2b", async () => {
  answer(ranked as ScreenerResult); renderPage(); await ready();
  expect(screen.queryByTestId("ex-screen-col-risk")).toBeNull();
  expect(screen.getByTestId("ex-screen-col-score")).toBeVisible();
  expect(screen.getAllByTestId("ex-score-chip")).toHaveLength(2);
  expect(within(screen.getByTestId("ex-screen-sort")).getByRole("option", { name: (n: string) => n === copy.sortLabels.score })).toBeVisible();
});
it("keeps a stale list usable with the shared notice", async () => {
  answer({ ...golden, stale: true } as ScreenerResult); renderPage(); await ready();
  expect(screen.getByTestId("ex-screen-stale")).toHaveTextContent(fill(exploreCopy.states.staleNotice, { date: formatDate(golden.as_of).replace(/^0/, "") }));
  expect(screen.getAllByTestId("ex-screen-row")).toHaveLength(2);
});
it("shows the filtered empty state with no table or pagination", async () => {
  answer(empty as ScreenerResult); renderPage();
  expect(await screen.findByTestId("ex-screen-empty")).toHaveTextContent(exploreCopy.states.emptyFilterDescription);
  expect(screen.queryByTestId("ex-screen-table")).toBeNull(); expect(screen.queryByTestId("ex-screen-pagination")).toBeNull();
});
it("resets empty filters to the default request and focuses Category", async () => {
  answer(empty as ScreenerResult); renderPage();
  fireEvent.click(await screen.findByRole("button", { name: (n: string) => n === exploreCopy.states.resetFilters }));
  await request(defaults); expect(Object.fromEntries(params())).toEqual({});
  expect(screen.getByTestId("ex-screen-filter-category")).toHaveFocus();
});
it("shows the catalogue empty copy without a reset action", async () => {
  answer({ ...empty, hint: "no_funds", applied_filters: [] } as ScreenerResult); renderPage("");
  expect(await screen.findByTestId("ex-screen-nofunds")).toHaveTextContent(copy.noFundsTitle);
  expect(screen.getByTestId("ex-screen-nofunds")).toHaveTextContent(copy.noFundsDescription);
  expect(within(screen.getByTestId("ex-screen-nofunds")).queryByRole("button")).toBeNull();
});
it("shows the first skeleton while keeping the header and filter card", () => {
  vi.mocked(api.getScreener).mockReturnValue(new Promise(() => {})); renderPage();
  expect(screen.getByTestId("ex-screen-loading")).toBeVisible(); expect(screen.getByTestId("ex-screen-filters")).toBeVisible();
  expect(screen.getByTestId("ex-screen-title")).toHaveTextContent(copy.title); expect(screen.queryByTestId("ex-screen-row")).toBeNull();
});
it("keeps the earlier table busy during a later request", async () => {
  renderPage(); await ready(); vi.mocked(api.getScreener).mockReturnValue(new Promise(() => {}));
  fireEvent.change(screen.getByTestId("ex-screen-filter-category"), { target: { value: "" } });
  await request({ ...defaults, cost_max: "1.0" });
  const table = screen.getByTestId("ex-screen-table");
  expect(table.closest('[aria-busy="true"]')).not.toBeNull(); expect(screen.getAllByTestId("ex-screen-row")).toHaveLength(2);
});
it.each([500, 422])("keeps filters usable after status %s and retries", async status => {
  vi.mocked(api.getScreener).mockRejectedValueOnce(new ApiError(status, "x")).mockResolvedValue(golden as ScreenerResult);
  renderPage(); const error = await screen.findByTestId("ex-screen-error");
  expect(screen.getByTestId("ex-screen-filter-category")).toBeEnabled();
  fireEvent.click(within(error).getByRole("button", { name: (n: string) => n === "Retry" })); await ready();
  expect(api.getScreener).toHaveBeenCalledTimes(2);
});
it("keeps working when either options request fails", async () => {
  vi.mocked(api.getCategories).mockRejectedValue(new ApiError(500, "x")); vi.mocked(api.getAmcs).mockRejectedValue(new ApiError(500, "x"));
  renderPage(); await ready();
  for (const id of ["category", "amc"]) expect(within(screen.getByTestId(`ex-screen-filter-${id}`)).getAllByRole("option").map(option => option.textContent)).toEqual([filters.any]);
});
it("reads a bad address as the defaults", async () => {
  renderPage("?plan=other&risk=extreme&history_min=7&sort=bogus&page=0"); await ready(); await request(defaults);
});
it.each(["?cost_max=50", "?ret3y_min=600", "?page=20000"])("ignores address values outside API bounds: %s", async search => {
  renderPage(search); await ready(); await request(defaults);
});
it("sends the exact uncoped size 25 URL for the initial address", async () => {
  vi.mocked(api.getScreener).mockRestore(); vi.spyOn(session, "getToken").mockReturnValue("test-token");
  const fetcher = vi.fn().mockImplementation(async () => Response.json(golden)); vi.stubGlobal("fetch", fetcher);
  renderPage(); await ready();
  const [url] = fetcher.mock.calls[0];
  expect(new URL(url).pathname + new URL(url).search).toBe("/explore/funds?category=flexi_cap&plan=direct&cost_max=1.0&sort=ret_3y&dir=desc&page=1&size=25");
});
it("debounces two slider changes into one settled request after 300 milliseconds", async () => {
  renderPage(); await ready(); vi.useFakeTimers(); vi.mocked(api.getScreener).mockClear();
  fireEvent.change(screen.getByTestId("ex-screen-filter-cost"), { target: { value: "1.1" } });
  await act(async () => { await vi.advanceTimersByTimeAsync(100); });
  fireEvent.change(screen.getByTestId("ex-screen-filter-cost"), { target: { value: "1.2" } });
  await act(async () => { await vi.advanceTimersByTimeAsync(299); }); expect(api.getScreener).not.toHaveBeenCalled();
  await act(async () => { await vi.advanceTimersByTimeAsync(1); });
  expect(api.getScreener).toHaveBeenCalledTimes(1);
  expect(vi.mocked(api.getScreener).mock.calls[0][0]).toEqual({ ...defaults, category: "flexi_cap", cost_max: "1.2" });
});

it("marks old rows busy while a new filter is debouncing", async () => {
  renderPage(); await ready(); vi.useFakeTimers(); vi.mocked(api.getScreener).mockClear();
  fireEvent.change(screen.getByTestId("ex-screen-filter-cost"), { target: { value: "1.1" } });
  expect(api.getScreener).not.toHaveBeenCalled();
  expect(screen.getByTestId("ex-screen-table").closest('[aria-busy="true"]')).not.toBeNull();
  expect(screen.getAllByTestId("ex-screen-row")).toHaveLength(2);
  expect(screen.getByTestId("ex-screen-count").closest('[aria-busy="true"]')).not.toBeNull();
});
it("does not reset a score sort from an answer to an older query", async () => {
  renderInShell(<><ScreenerPage /><NewScoreQuery /><LocationProbe /></>, { path: "/explore/screener" });
  await ready(); vi.useFakeTimers();
  vi.mocked(api.getScreener).mockResolvedValue(ranked as ScreenerResult);
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === copy.sortLabels.score }));
  expect(params().get("sort")).toBe("score");
  await act(async () => { await vi.advanceTimersByTimeAsync(300); });
  expect(params().get("sort")).toBe("score");
  await act(async () => { await vi.advanceTimersByTimeAsync(300); });
  expect(vi.mocked(api.getScreener).mock.calls.at(-1)?.[0]).toEqual({ ...defaults, category: "large_cap", sort: "score" });
});
