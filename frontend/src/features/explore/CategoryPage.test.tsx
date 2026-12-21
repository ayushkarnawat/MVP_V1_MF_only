import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { invalidateApiCache } from "@/lib/apiClient";
import { paths } from "@/shell/nav/paths";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import type { ScopeValue } from "@/shell/scope/scopeTypes";
import * as session from "@/features/auth/session";
import { shortCategory } from "@/features/individual-fund/fundFormat";
import { exploreCopy as copy, exploreListCopy } from "./exploreCopy";
import categoriesFixture from "./fixtures/categories_flexi.json";
import fixture from "./fixtures/category_funds_flexi.json";
import ranked from "./fixtures/category_funds_flexi_ranked.json";
import type { CategoryFundList, CategoriesResult } from "./types";
import { CategoryPage } from "./CategoryPage";

const fetcher = vi.fn<typeof fetch>();
let data: CategoryFundList;
let categories: CategoriesResult;
let listState: "ready" | "loading" | "error";
let categoriesState: "ready" | "error";
const prefix = "ex-cat";
const key = "flexi_cap";
const listPath = "/explore/categories/flexi_cap/funds";
const defaultQuery = "?plan=direct&sort=ret_3y&dir=desc&page=1&size=25";
beforeEach(() => {
  invalidateApiCache();
  vi.useFakeTimers({ toFake: ["Date"] }); vi.setSystemTime(new Date("2026-12-07T12:00:00Z"));
  vi.spyOn(session, "getToken").mockReturnValue("test-token");
  data = structuredClone(fixture) as CategoryFundList;
  categories = structuredClone(categoriesFixture) as CategoriesResult;
  
  listState = "ready"; categoriesState = "ready";
  fetcher.mockReset().mockImplementation(async input => {
    const url = new URL(String(input), "http://localhost");
    if (url.pathname === listPath) {
      if (listState === "loading") return new Promise<Response>(() => {});
      if (listState === "error") return Response.json({ detail: "Fixture list failure" }, { status: 503 });
      return Response.json({ ...data, plan: url.searchParams.get("plan"), page: Number(url.searchParams.get("page")) });
    }
    if (url.pathname === "/explore/categories") {
      if (categoriesState === "error") return Response.json({ detail: "Fixture category failure" }, { status: 503 });
      return Response.json(categories);
    }
    throw new Error(`Unexpected request: ${url.pathname}${url.search}`);
  });
  vi.stubGlobal("fetch", fetcher);
});
afterEach(() => { cleanup(); invalidateApiCache(); vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
function Address() { const location = useLocation(); return <output data-testid="test-address">{location.pathname}{location.search}</output>; }
function mount(query = "") {
  render(<MemoryRouter initialEntries={[paths.explore.category(key) + query]}><Address /><Routes>
    <Route path="/explore/categories/:categoryKey" element={<CategoryPage />} />
    <Route path="/explore/funds/:schemeId" element={<div />} />
  </Routes></MemoryRouter>);
}
function requests() { return fetcher.mock.calls.map(([url]) => { const parsed = new URL(String(url), "http://localhost"); return parsed.pathname + parsed.search; }); }
async function ready() { return screen.findByTestId(`${prefix}-table`); }
async function sent(query: string) { await waitFor(() => expect(requests()).toContain(listPath + query)); await ready(); }
function address() { return new URL(screen.getByTestId("test-address").textContent ?? "", "http://localhost"); }
function assertAddress(expected: Record<string, string>) {
  const params = address().searchParams;
  for (const [key, value] of Object.entries(expected)) expect(params.get(key)).toBe(value);
}
it("renders the ready default page with no rank or score elements or sort options", async () => {
  mount(); await ready();
  expect(screen.getByTestId(`${prefix}-page`)).toBeInTheDocument();
  expect(screen.getByTestId("ex-cat-title")).toHaveTextContent(copy.category.title.replace("{name}", shortCategory(categories.rows[0].name)));
  expect(screen.getByTestId("ex-cat-subline")).toHaveTextContent(copy.category.subline.replace("{count}", String(categories.rows[0].fund_count)).replace("{plan}", copy.category.planDirect).replace("{date}", "7 Dec 2026"));
  expect(screen.getByTestId("ex-cat-explainer")).toHaveTextContent(data.explainer?.invests ?? "");
  for (const id of [`${prefix}-col-rank`, `${prefix}-col-score`, "ex-score-rank", "ex-score-chip"]) expect(screen.queryByTestId(id)).not.toBeInTheDocument();
  const sort = screen.getByTestId(`${prefix}-sort`);
  expect(sort.tagName).toBe("SELECT"); expect(sort).toHaveValue("ret_3y");
  expect(sort).toHaveAccessibleName(copy.category.sortLabel.replace("{column}", copy.category.sort3y));
  for (const label of [copy.category.sortRank, copy.category.sortScore]) expect(within(sort).queryByRole("option", { name: label })).not.toBeInTheDocument();
  expect(within(sort).getAllByRole("option").map(option => option.textContent)).toEqual(expect.arrayContaining([copy.category.sort3y, copy.category.sort1y, copy.category.sort5y, copy.category.sortCost, copy.category.sortSize, copy.category.sortName]));
  expect(screen.getAllByTestId(`${prefix}-row`)).toHaveLength(6);
  await sent(defaultQuery);
});
it("shows the held badge on the held fund", async () => {
  mount(); await ready();
  const rows = screen.getAllByTestId(`${prefix}-row`);
  rows.forEach((row, index) => expect(within(row).queryAllByTestId("ex-held-badge")).toHaveLength(data.rows[index].held ? 1 : 0));
  expect(within(rows[0]).getByTestId("ex-held-badge")).toHaveTextContent(copy.heldBadge);
});
it("shows the limited data state on a flagged row", async () => {
  mount(); await ready(); const row = screen.getAllByTestId(`${prefix}-row`)[4];
  expect(within(row).getByTestId("ex-cat-chip-limited")).toHaveTextContent(copy.states.limitedData);
  expect(within(row).queryByTestId("ex-cat-chip-young")).not.toBeInTheDocument();
});
it("shows the under three years state when only a one year return exists", async () => {
  mount(); await ready(); const row = screen.getAllByTestId(`${prefix}-row`)[5];
  expect(within(row).getByTestId("ex-cat-chip-young")).toHaveTextContent(copy.states.underThreeYears);
  expect(within(row).queryByTestId("ex-cat-chip-limited")).not.toBeInTheDocument();
});
it("loads the Regular plan and names it in the subline and footnote", async () => {
  mount("?plan=regular&sort=ret_3y&dir=desc&page=1"); await ready();
  await sent("?plan=regular&sort=ret_3y&dir=desc&page=1&size=25");
  expect(screen.getByTestId(`${prefix}-subline`)).toHaveTextContent(copy.category.subline.replace("{count}", String(categories.rows[0].fund_count)).replace("{plan}", copy.category.planRegular).replace("{date}", "7 Dec 2026"));
  expect(screen.getByTestId(`${prefix}-footnote`)).toHaveTextContent(copy.category.footnote.replace("{plan}", copy.category.planRegular).replace("{date}", "7 Dec 2026"));
  expect(screen.getByRole("button", { name: copy.category.planRegular })).toHaveAttribute("aria-pressed", "true");
});
it("shows a stale notice with its date while leaving the table usable", async () => {
  data.stale = true; data.as_of = "2026-11-04"; mount(); await ready();
  const stale = screen.getByTestId(`${prefix}-stale`);
  expect(stale.matches('[role="status"]') ? stale : within(stale).getByRole("status")).toHaveTextContent(copy.states.staleNotice.replace("{date}", "4 Nov 2026"));
  expect(stale.compareDocumentPosition(screen.getByTestId(`${prefix}-table`)) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(screen.getAllByTestId(`${prefix}-row-link`)[0]).toHaveAttribute("href", paths.explore.fund(data.rows[0].scheme_id));
});
it("shows the empty state for a plan with no funds", async () => {
  data.rows = []; data.total = 0; mount();
  const empty = await screen.findByTestId(`${prefix}-empty`);
  expect(empty).toHaveTextContent(copy.category.emptyTitle); expect(empty).toHaveTextContent(copy.category.emptyDescription);
  expect(screen.queryByTestId(`${prefix}-table`)).not.toBeInTheDocument();
});
it("keeps the header available while the list region loads", async () => {
  listState = "loading"; mount();
  expect(await screen.findByTestId("ex-cat-title")).toBeInTheDocument();
  const loading = screen.getByTestId(`${prefix}-loading`);
  expect(within(loading).getByRole("status")).toBeInTheDocument();
  expect(screen.queryByTestId(`${prefix}-table`)).not.toBeInTheDocument();
});
it("keeps a list failure local and retries the affected region", async () => {
  listState = "error"; mount(); const error = await screen.findByTestId(`${prefix}-error`);
  expect(screen.getByTestId("ex-cat-title")).toBeInTheDocument();
  const alert = within(error).getByRole("alert"); listState = "ready";
  fireEvent.click(within(alert).getByRole("button")); await ready();
  expect(requests().filter(url => url === listPath + defaultQuery)).toHaveLength(2);
});
it("keeps plan, sort, direction and page in the address and sends size twenty five", async () => {
  data.total = 76; mount("?plan=regular&sort=cost&dir=asc&page=2"); await ready();
  await sent("?plan=regular&sort=cost&dir=asc&page=2&size=25");
  assertAddress({ plan: "regular", sort: "cost", dir: "asc", page: "2" });
  fireEvent.click(within(screen.getByTestId(`${prefix}-pagination`)).getByRole("button", { name: exploreListCopy.next }));
  await sent("?plan=regular&sort=cost&dir=asc&page=3&size=25");
  assertAddress({ plan: "regular", sort: "cost", dir: "asc", page: "3" });
});
it("resets page to one when the plan changes while preserving the sort", async () => {
  data.total = 76; mount("?plan=direct&sort=cost&dir=asc&page=2"); await ready();
  fireEvent.click(screen.getByRole("button", { name: copy.category.planRegular }));
  await sent("?plan=regular&sort=cost&dir=asc&page=1&size=25");
  assertAddress({ plan: "regular", sort: "cost", dir: "asc", page: "1" });
});
it("resets page on sort changes and uses the first and second click directions", async () => {
  data.total = 76; mount("?plan=regular&sort=ret_3y&dir=desc&page=2"); await ready();
  fireEvent.change(screen.getByTestId(`${prefix}-sort`), { target: { value: "cost" } });
  await sent("?plan=regular&sort=cost&dir=asc&page=1&size=25");
  assertAddress({ plan: "regular", sort: "cost", dir: "asc", page: "1" });
  fireEvent.click(within(screen.getByRole("columnheader", { name: copy.category.colCost })).getByRole("button"));
  await sent("?plan=regular&sort=cost&dir=desc&page=1&size=25");
  expect(screen.getByRole("columnheader", { name: copy.category.colCost })).toHaveAttribute("aria-sort", "descending");
  fireEvent.click(within(screen.getByRole("columnheader", { name: copy.category.col1y })).getByRole("button"));
  await sent("?plan=regular&sort=ret_1y&dir=desc&page=1&size=25");
});
it("keeps the unbuilt filters, risk, banner and extra strips absent", async () => {
  mount(); await ready();
  for (const name of [/^Fund house/, /^Cost ▾$/, /^Size ▾$/, /Hide funds I hold/]) {
    expect(screen.queryByRole("button", { name })).not.toBeInTheDocument();
    expect(screen.queryByRole("combobox", { name })).not.toBeInTheDocument();
  }
  expect(screen.queryByRole("columnheader", { name: /Risk/ })).not.toBeInTheDocument();
  expect(screen.queryByText(/Ranks and scores appear only after legal review/)).not.toBeInTheDocument();
  expect(screen.queryByText(/How the score is calculated/)).not.toBeInTheDocument();
  expect(document.querySelector('[data-testid*="top-funds"], [data-testid*="top-strip"]')).toBeNull();
  expect(screen.queryByTestId("ex-cat-search")).not.toBeInTheDocument();
});

it("shows rank and score columns, cells and sort options for the ranked fixture", async () => {
  data = structuredClone(ranked) as CategoryFundList; mount(); await ready();
  expect(screen.getByTestId("ex-cat-col-rank")).toBeInTheDocument(); expect(screen.getByTestId("ex-cat-col-score")).toBeInTheDocument();
  expect(screen.getAllByTestId("ex-score-rank")).toHaveLength(6); expect(screen.getAllByTestId("ex-score-chip")).toHaveLength(6);
  const sort = screen.getByTestId("ex-cat-sort");
  for (const name of [copy.category.sortRank, copy.category.sortScore]) expect(within(sort).getByRole("option", { name })).toBeInTheDocument();
  expect(screen.getAllByLabelText(copy.score.notRanked)).toHaveLength(2);
  expect(screen.getAllByRole("img", { name: copy.score.notScored })).toHaveLength(2);
});
it("shows rank and score independently when only one has values", async () => {
  data.rows[0].rank = 1; mount(); await ready();
  expect(screen.getByTestId("ex-cat-col-rank")).toBeInTheDocument(); expect(screen.queryByTestId("ex-cat-col-score")).not.toBeInTheDocument();
  cleanup(); invalidateApiCache(); data.rows[0].rank = null; data.rows[0].score = "78.000000";
  mount(); await ready(); expect(screen.queryByTestId("ex-cat-col-rank")).not.toBeInTheDocument(); expect(screen.getByTestId("ex-cat-col-score")).toBeInTheDocument();
});
it("omits a missing explainer without leaving an empty card", async () => {
  data.explainer = null; mount(); await ready(); expect(screen.queryByTestId("ex-cat-explainer")).not.toBeInTheDocument();
});
it("renders nothing extra for funds held by another member", async () => {
  data.rows[1].held_by_other_members = ["Synthetic Member"]; mount(); await ready();
  expect(screen.queryByText("Synthetic Member")).not.toBeInTheDocument();
  expect(within(screen.getAllByTestId("ex-cat-row")[1]).queryByTestId("ex-held-badge")).not.toBeInTheDocument();
});
it("keeps the list usable when the category directory fails and retries that region", async () => {
  categoriesState = "error"; mount(); await ready();
  const error = await screen.findByTestId("ex-cat-error"); categoriesState = "ready";
  fireEvent.click(within(error).getByRole("button"));
  expect(await screen.findByTestId("ex-cat-title")).toHaveTextContent(copy.category.title.replace("{name}", shortCategory(categories.rows[0].name)));
  expect(requests().filter(url => url.startsWith(listPath))).toHaveLength(1);
});

it("opens the selected fund from the page table", async () => {
  mount(); await ready(); fireEvent.click(screen.getAllByTestId(`${prefix}-row-link`)[0]);
  await waitFor(() => expect(address().pathname).toBe(paths.explore.fund(data.rows[0].scheme_id)));
});

it("uses descending returns and size and ascending name on first header clicks", async () => {
  mount(); await ready();
  for (const [label, key, dir] of [
    [copy.category.colFund, "name", "asc"], [copy.category.col5y, "ret_5y", "desc"],
    [copy.category.colSize, "size", "desc"], [copy.category.col3y, "ret_3y", "desc"],
  ]) {
    fireEvent.click(within(screen.getByRole("columnheader", { name: label })).getByRole("button"));
    await sent(`?plan=direct&sort=${key}&dir=${dir}&page=1&size=25`);
    await waitFor(() => expect(screen.getByRole("columnheader", { name: label })).toHaveAttribute("aria-sort", dir === "asc" ? "ascending" : "descending"));
  }
});

it("uses ascending rank and descending score when their headers become available", async () => {
  data = structuredClone(ranked) as CategoryFundList; mount(); await ready();
  fireEvent.click(within(screen.getByTestId("ex-cat-col-rank")).getByRole("button"));
  await sent("?plan=direct&sort=rank&dir=asc&page=1&size=25");
  await waitFor(() => expect(screen.getByTestId("ex-cat-col-rank")).toHaveAttribute("aria-sort", "ascending"));
  fireEvent.click(within(screen.getByTestId("ex-cat-col-score")).getByRole("button"));
  await sent("?plan=direct&sort=score&dir=desc&page=1&size=25");
});
it("falls back to page 1 for a page above the API limit", async () => {
  mount("?page=10001"); await sent(defaultQuery);
});
it("sends the member id as scope in member view", async () => {
  render(<ScopeContext.Provider value={{ viewMode: "member", memberId: "m-1" } as ScopeValue}><MemoryRouter initialEntries={[paths.explore.category(key)]}><Routes>
    <Route path="/explore/categories/:categoryKey" element={<CategoryPage />} />
  </Routes></MemoryRouter></ScopeContext.Provider>);
  await waitFor(() => expect(requests()).toContain(listPath + defaultQuery + "&scope=m-1"));
  expect(requests()).toContain("/explore/categories?scope=m-1");
});
