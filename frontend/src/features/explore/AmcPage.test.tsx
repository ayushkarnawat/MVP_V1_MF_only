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
import fixture from "./fixtures/amc_funds_meridian.json";
import amcsFixture from "./fixtures/amcs_meridian.json";
import { RankedFundTable } from "./components/RankedFundTable";
import type { CategoryFundList, CategoriesResult, AmcDirectory } from "./types";
import { AmcPage } from "./AmcPage";

const fetcher = vi.fn<typeof fetch>();
let data: CategoryFundList;
let categories: CategoriesResult;
let directory: AmcDirectory;
let listState: "ready" | "loading" | "error";
let directoryState: "ready" | "error";
let categoriesState: "ready" | "error";
const prefix = "ex-amc";
const key = "meridian_mutual_fund";
const listPath = "/explore/amcs/meridian_mutual_fund/funds";
const defaultQuery = "?plan=direct&sort=ret_3y&dir=desc&page=1&size=25";
beforeEach(() => {
  invalidateApiCache();
  vi.useFakeTimers({ toFake: ["Date"] }); vi.setSystemTime(new Date("2026-12-07T12:00:00Z"));
  vi.spyOn(session, "getToken").mockReturnValue("test-token");
  data = structuredClone(fixture) as CategoryFundList;
  categories = structuredClone(categoriesFixture) as CategoriesResult;
  directory = structuredClone(amcsFixture) as AmcDirectory;
  categories.rows.push(...[ ["large_cap", "Equity Scheme - Large Cap Fund"], ["liquid", "Debt Scheme - Liquid Fund"] ].map(([key, name]) => ({ ...categories.rows[0], key, name })));
  listState = "ready"; directoryState = "ready"; categoriesState = "ready";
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
    if (url.pathname === "/explore/amcs") {
      if (directoryState === "error") return Response.json({ detail: "Fixture directory failure" }, { status: 503 });
      return Response.json(directory);
    }
    throw new Error(`Unexpected request: ${url.pathname}${url.search}`);
  });
  vi.stubGlobal("fetch", fetcher);
});
afterEach(() => { cleanup(); invalidateApiCache(); vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
function Address() { const location = useLocation(); return <output data-testid="test-address">{location.pathname}{location.search}</output>; }
function mount(query = "") {
  render(<MemoryRouter initialEntries={[paths.explore.amc(key) + query]}><Address /><Routes>
    <Route path="/explore/amcs/:amcKey" element={<AmcPage />} />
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
  expect(RankedFundTable).toBeTypeOf("function");
  expect(screen.getByTestId("ex-amc-name")).toHaveTextContent(directory.rows[0].name);
  screen.getAllByTestId("ex-amc-row").forEach((row, index) => {
    const category = categories.rows.find(category => category.key === data.rows[index].category_key);
    expect(row).toHaveTextContent(shortCategory(category?.name));
    expect(row).not.toHaveTextContent(directory.rows[0].name);
  });
  expect(screen.queryByTestId("ex-cat-explainer")).not.toBeInTheDocument();
  for (const id of [`${prefix}-col-rank`, `${prefix}-col-score`, "ex-score-rank", "ex-score-chip"]) expect(screen.queryByTestId(id)).not.toBeInTheDocument();
  const sort = screen.getByTestId(`${prefix}-sort`);
  expect(sort.tagName).toBe("SELECT"); expect(sort).toHaveValue("ret_3y");
  expect(sort).toHaveAccessibleName(copy.category.sortLabel.replace("{column}", copy.category.sort3y));
  for (const label of [copy.category.sortRank, copy.category.sortScore]) expect(within(sort).queryByRole("option", { name: label })).not.toBeInTheDocument();
  expect(within(sort).getAllByRole("option").map(option => option.textContent)).toEqual(expect.arrayContaining([copy.category.sort3y, copy.category.sort1y, copy.category.sort5y, copy.category.sortCost, copy.category.sortSize, copy.category.sortName]));
  expect(screen.getAllByTestId(`${prefix}-row`)).toHaveLength(6);
  await sent(defaultQuery);
  expect(requests()).toContain("/explore/amcs?plan=direct");
});
it("shows the held badge on the held fund", async () => {
  mount(); await ready();
  const rows = screen.getAllByTestId(`${prefix}-row`);
  rows.forEach((row, index) => expect(within(row).queryAllByTestId("ex-held-badge")).toHaveLength(data.rows[index].held ? 1 : 0));
  expect(within(rows[0]).getByTestId("ex-held-badge")).toHaveTextContent(copy.heldBadge);
});
it("uses the Limited data and Under 3 years chips on the matching rows", async () => {
  mount(); await ready(); const rows = screen.getAllByTestId(`${prefix}-row`);
  expect(rows[4]).toHaveTextContent(copy.states.limitedData); expect(rows[4]).not.toHaveTextContent(copy.states.underThreeYears);
  expect(rows[5]).toHaveTextContent(copy.states.underThreeYears); expect(rows[5]).not.toHaveTextContent(copy.states.limitedData);
});
it("loads the Regular plan and names it in the subline and footnote", async () => {
  mount("?plan=regular&sort=ret_3y&dir=desc&page=1"); await ready();
  await sent("?plan=regular&sort=ret_3y&dir=desc&page=1&size=25");
  expect(requests()).toContain("/explore/amcs?plan=regular");
  expect(screen.getByTestId(`${prefix}-subline`)).toHaveTextContent(copy.category.subline.replace("{count}", "6").replace("{plan}", copy.category.planRegular).replace("{date}", "7 Dec 2026"));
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
  expect(await screen.findByTestId("ex-amc-header")).toBeInTheDocument();
  const loading = screen.getByTestId(`${prefix}-loading`);
  expect(within(loading).getByRole("status")).toBeInTheDocument();
  expect(screen.queryByTestId(`${prefix}-table`)).not.toBeInTheDocument();
});
it("keeps a list failure local and retries the affected region", async () => {
  listState = "error"; mount(); const error = await screen.findByTestId(`${prefix}-error`);
  expect(screen.getByTestId("ex-amc-header")).toBeInTheDocument();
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

it("shows Score when present but never Rank even for a ranked payload", async () => {
  for (const row of data.rows) { row.rank = 1; row.score = "78.000000"; }
  mount(); await ready();
  expect(screen.getByTestId("ex-amc-col-score")).toBeInTheDocument();
  expect(screen.getAllByTestId("ex-score-chip")).toHaveLength(6);
  expect(screen.queryByTestId("ex-amc-col-rank")).not.toBeInTheDocument(); expect(screen.queryByTestId("ex-score-rank")).not.toBeInTheDocument();
  const sort = screen.getByTestId("ex-amc-sort");
  expect(within(sort).queryByRole("option", { name: copy.category.sortRank })).not.toBeInTheDocument();
  expect(within(sort).getByRole("option", { name: copy.category.sortScore })).toBeInTheDocument();
});
it("shows a not found state for a route key absent from the directory", async () => {
  directory.rows = []; mount();
  const empty = await screen.findByTestId("ex-amc-not-found");
  expect(empty).toHaveTextContent(copy.amc.notFoundTitle); expect(empty).toHaveTextContent(copy.amc.notFoundDescription);
  expect(within(empty).getByRole("link", { name: copy.category.crumbRoot })).toHaveAttribute("href", paths.explore.root());
  expect(screen.queryByTestId("ex-amc-table")).not.toBeInTheDocument();
});
it("leaves category second lines empty when the category call fails", async () => {
  categoriesState = "error"; mount(); await ready();
  for (const row of screen.getAllByTestId("ex-amc-row")) {
    for (const category of categories.rows) expect(within(row).queryByText(shortCategory(category.name), { exact: true })).not.toBeInTheDocument();
    for (const key of ["flexi_cap", "large_cap", "liquid"]) expect(within(row).queryByText(key, { exact: true })).not.toBeInTheDocument();
  }
});
it("keeps a directory failure local while leaving the fund table usable", async () => {
  directoryState = "error"; mount(); await ready(); const error = await screen.findByTestId("ex-amc-error");
  directoryState = "ready"; fireEvent.click(within(error).getByRole("button"));
  expect(await screen.findByTestId("ex-amc-name")).toHaveTextContent(directory.rows[0].name);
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
it("falls back to page 1 for a page above the API limit", async () => {
  mount("?page=10001"); await sent(defaultQuery);
});
it("sends the member id as scope in member view", async () => {
  render(<ScopeContext.Provider value={{ viewMode: "member", memberId: "m-1" } as ScopeValue}><MemoryRouter initialEntries={[paths.explore.amc(key)]}><Routes>
    <Route path="/explore/amcs/:amcKey" element={<AmcPage />} />
  </Routes></MemoryRouter></ScopeContext.Provider>);
  await waitFor(() => expect(requests()).toContain(listPath + defaultQuery + "&scope=m-1"));
  expect(requests()).toContain("/explore/categories?scope=m-1");
});
