import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { Route, Routes, useLocation, useNavigationType } from "react-router";
import { renderInShell } from "@/shell/testing";
import { ApiError, invalidateApiCache } from "@/lib/apiClient";
import { formatPercent } from "@/lib/format";
import * as session from "../auth/session";
import * as api from "./api";
import { COMPARE_TRAY_STORAGE_KEY, useCompareTray } from "./useCompareTray";
import { compareSchema, searchSchema, type CategoriesResult, type CompareResult, type SearchResult } from "./types";
import { exploreCompareCopy as copy } from "./exploreCopy";
import golden from "./fixtures/compare.json";
import two from "./fixtures/compare_two.json";
import one from "./fixtures/compare_one.json";
import categories from "./fixtures/categories.json";
import search from "./fixtures/search.json";
import FundComparePage from "./FundComparePage";

vi.mock("./useCompareTray", async importOriginal => ({ ...await importOriginal<typeof import("./useCompareTray")>(), useCompareTray: vi.fn(() => { throw new Error("The compare page must not read the tray"); }) }));
const fill = (template: string, values: Record<string, string>) => template.replace(/\{(\w+)\}/g, (_, key: string) => values[key]);
const ids = golden.rows.map(row => row.scheme_id);
function LocationProbe() {
  const { pathname, search } = useLocation(); const action = useNavigationType();
  return <output data-testid="probe" data-action={action}>{pathname + search}</output>;
}
function params() { return new URLSearchParams(screen.getByTestId("probe").textContent?.split("?")[1] ?? ""); }
function renderPage(search = `?ids=${ids.join(",")}`) {
  return renderInShell(<><Routes><Route path="/explore/compare" element={<FundComparePage />} /></Routes><LocationProbe /></>, { path: `/explore/compare${search}` });
}
function answer(data: CompareResult) { expect(compareSchema.check(data, "data")).toEqual([]); vi.mocked(api.getCompare).mockResolvedValue(data); }
async function ready() { await screen.findByTestId("ex-compare-table"); }
async function requested(expected: string[]) { await waitFor(() => expect(vi.mocked(api.getCompare).mock.calls.at(-1)?.[0]).toEqual(expected), { timeout: 1500 }); }
beforeEach(() => {
  sessionStorage.removeItem(COMPARE_TRAY_STORAGE_KEY);
  vi.spyOn(sessionStorage, "getItem"); vi.spyOn(sessionStorage, "setItem"); vi.spyOn(sessionStorage, "removeItem");
  vi.mocked(useCompareTray).mockClear();
  vi.spyOn(api, "getCompare").mockResolvedValue(golden as CompareResult);
  vi.spyOn(api, "getCategories").mockResolvedValue(categories as CategoriesResult);
  vi.spyOn(api, "searchFunds").mockResolvedValue(search as SearchResult);
});
afterEach(() => {
  expect(useCompareTray).not.toHaveBeenCalled();
  expect(vi.mocked(sessionStorage.getItem).mock.calls.filter(([key]) => key === COMPARE_TRAY_STORAGE_KEY)).toEqual([]);
  expect(vi.mocked(sessionStorage.setItem).mock.calls.filter(([key]) => key === COMPARE_TRAY_STORAGE_KEY)).toEqual([]);
  expect(vi.mocked(sessionStorage.removeItem).mock.calls.filter(([key]) => key === COMPARE_TRAY_STORAGE_KEY)).toEqual([]);
  expect(sessionStorage.getItem(COMPARE_TRAY_STORAGE_KEY)).toBeNull();
  vi.restoreAllMocks(); vi.unstubAllGlobals(); invalidateApiCache();
});
it("shows three funds the shared header pair entries and portfolio reasons", async () => {
  renderPage(); await ready(); await requested(ids);
  expect(screen.getByTestId("ex-compare-title")).toHaveTextContent(copy.title);
  expect(screen.getByTestId("ex-compare-subtitle")).toHaveTextContent(copy.subline);
  expect(screen.getAllByTestId("ex-compare-col")).toHaveLength(3);
  expect(screen.getAllByTestId("ex-compare-pair")).toHaveLength(3);
  expect(screen.getByTestId("ex-compare-row-portfolio")).toHaveTextContent(copy.portfolioNeedsStatement);
  expect(screen.getByTestId("ex-compare-footnote")).toHaveTextContent(copy.footnoteDisclaimer);
  for (const label of ["Download PDF report", "Month", "Ask about this fund", "Watchlist and report"]) expect(screen.queryByText(label)).toBeNull();
});
it("requests address ids in order without caching even on repeat visits", async () => {
  vi.mocked(api.getCompare).mockRestore(); vi.spyOn(session, "getToken").mockReturnValue("test-token");
  const fetcher = vi.fn().mockImplementation(async () => Response.json(golden)); vi.stubGlobal("fetch", fetcher);
  const first = renderPage("?ids=a,b,c"); await ready(); first.unmount(); renderPage("?ids=a,b,c"); await ready();
  expect(fetcher).toHaveBeenCalledTimes(2);
  for (const [url, options] of fetcher.mock.calls) {
    expect(new URL(url).pathname).toBe("/explore/compare"); expect(new URL(url).searchParams.get("ids")).toBe("a,b,c"); expect(options.cache).toBe("no-store");
  }
});
it("shows two columns with one pair", async () => { answer(two as CompareResult); renderPage(`?ids=${ids.slice(0, 2).join(",")}`); await ready(); await requested(ids.slice(0, 2)); expect(screen.getAllByTestId("ex-compare-col")).toHaveLength(2); expect(screen.getAllByTestId("ex-compare-pair")).toHaveLength(1); });
it("allows one column and omits the pair row", async () => { answer(one as CompareResult); renderPage(`?ids=${ids[0]}`); await ready(); expect(screen.getAllByTestId("ex-compare-col")).toHaveLength(1); expect(screen.queryByTestId("ex-compare-row-pairs")).toBeNull(); });
it("shows an empty block and add action with no ids and no compare request", async () => {
  renderPage(""); expect(await screen.findByTestId("ex-compare-empty")).toHaveTextContent(copy.emptyTitle);
  expect(screen.getByTestId("ex-compare-empty")).toHaveTextContent(copy.emptyDescription);
  expect(screen.getByRole("button", { name: (n: string) => n === copy.addFund })).toBeEnabled(); expect(api.getCompare).not.toHaveBeenCalled();
});
it("warns on four ids and requests only the first three", async () => {
  renderPage("?ids=a,b,c,d"); await ready(); await requested(["a", "b", "c"]);
  expect(screen.getByTestId("ex-compare-toomany")).toHaveRole("status"); expect(screen.getByTestId("ex-compare-toomany")).toHaveTextContent(copy.tooMany);
});
it("deduplicates ids while keeping their address order", async () => { answer(two as CompareResult); renderPage("?ids=b,b,a"); await ready(); await requested(["b", "a"]); });
it("shows the unavailable title for an unknown fund while keeping the header", async () => {
  vi.mocked(api.getCompare).mockRejectedValue(new ApiError(404, { code: "scheme_not_found" })); renderPage();
  expect(await screen.findByText(copy.notFoundTitle)).toBeVisible(); expect(screen.getByTestId("ex-compare-title")).toHaveTextContent(copy.title);
});
it.each(["invalid_id", "no_ids"])("shows the invalid link title for %s", async code => {
  vi.mocked(api.getCompare).mockRejectedValue(new ApiError(422, { code })); renderPage(); expect(await screen.findByText(copy.invalidTitle)).toBeVisible();
});
it("shows a retryable request failure", async () => {
  vi.mocked(api.getCompare).mockRejectedValueOnce(new ApiError(500, "x")).mockResolvedValue(golden as CompareResult); renderPage();
  fireEvent.click(within(await screen.findByTestId("ex-compare-error")).getByRole("button", { name: (n: string) => n === "Retry" })); await ready(); expect(api.getCompare).toHaveBeenCalledTimes(2);
});
it("shows a skeleton with the header while loading", () => {
  vi.mocked(api.getCompare).mockReturnValue(new Promise(() => {})); renderPage(); expect(screen.getByTestId("ex-compare-loading")).toBeVisible(); expect(screen.getByTestId("ex-compare-title")).toHaveTextContent(copy.title);
});
it("removes the middle fund by replacing the address and focuses Add", async () => {
  renderPage(); await ready(); answer({ ...golden, rows: [golden.rows[0], golden.rows[2]], pair_overlaps: [golden.pair_overlaps[1]] } as CompareResult);
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === fill(copy.removeFund, { name: golden.rows[1].name }) }));
  await requested([ids[0], ids[2]]); expect(params().get("ids")).toBe([ids[0], ids[2]].join(","));
  expect(screen.getByTestId("probe")).toHaveAttribute("data-action", "REPLACE"); expect(screen.getByTestId("ex-compare-add-button")).toHaveFocus();
});
it("removing the last fund moves focus to the empty-state add button", async () => {
  answer(one as CompareResult); renderPage(`?ids=${ids[0]}`); await ready();
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === fill(copy.removeFund, { name: one.rows[0].name }) }));
  const empty = await screen.findByTestId("ex-compare-empty");
  await waitFor(() => expect(within(empty).getByRole("button")).toHaveFocus());
});
it.each(["Enter", "click"])("appends an added fund with %s closes the box and focuses its new header", async method => {
  expect(searchSchema.check(search, "search")).toEqual([]);
  const initial = { ...one, rows: [golden.rows[1]] } as CompareResult; answer(initial);
  renderPage(`?ids=${ids[1]}`); await ready();
  fireEvent.click(screen.getByTestId("ex-compare-add-button")); const input = screen.getByRole("combobox");
  fireEvent.change(input, { target: { value: "am" } });
  const option = (await screen.findAllByRole("option"))[0];
  answer({ ...two, rows: [golden.rows[1], golden.rows[0]] } as CompareResult);
  if (method === "Enter") { fireEvent.keyDown(input, { key: "Home" }); fireEvent.keyDown(input, { key: "Enter" }); } else fireEvent.click(option);
  await requested([ids[1], search.all_funds[0].scheme_id]);
  expect(params().get("ids")).toBe([ids[1], search.all_funds[0].scheme_id].join(","));
  expect(screen.queryByTestId("ex-compare-add-listbox")).toBeNull();
  await waitFor(() => expect(screen.getAllByTestId("ex-compare-col").at(-1)).toHaveFocus());
  expect(screen.getByTestId("probe")).toHaveAttribute("data-action", "REPLACE");
});
it("disables adding at three funds and explains the limit", async () => {
  renderPage(); await ready(); const button = screen.getByTestId("ex-compare-add-button");
  expect(button).toHaveAttribute("aria-disabled", "true"); expect(screen.getByText(copy.addFull)).toBeVisible(); fireEvent.click(button);
  expect(screen.queryByRole("combobox")).toBeNull();
});
it("keeps nonalphabetical API column order", async () => {
  const data = structuredClone(golden) as CompareResult; data.rows.reverse(); answer(data); renderPage(`?ids=${[...ids].reverse().join(",")}`); await ready();
  const cols = screen.getAllByTestId("ex-compare-col"); data.rows.forEach((row, i) => expect(cols[i]).toHaveTextContent(row.name));
});
it("shows the Top 10 weight and Manager rows with the values of the answer", async () => {
  renderPage(); await ready(); await requested(ids);
  const top10 = screen.getByTestId("ex-compare-row-top10"); expect(top10).toBeInTheDocument();
  expect(within(top10).getAllByRole("cell")[0].textContent).toBe(formatPercent(golden.rows[0].top10_weight, { digits: 0 }));
  const manager = screen.getByTestId("ex-compare-row-manager"); expect(manager).toBeInTheDocument();
  const managerCells = within(manager).getAllByRole("cell");
  expect(managerCells[0].textContent).toBe(`${golden.rows[0].manager_name}, ${golden.rows[0].manager_since!.slice(0, 4)}`);
  expect(managerCells[2].textContent).toBe(copy.managerNotAvailable);
  expect(screen.getByRole("rowheader", { name: copy.rowTop10 })).toBeInTheDocument();
  expect(screen.getByRole("rowheader", { name: copy.rowManager })).toBeInTheDocument();
});
