import { fireEvent, render, screen, within } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { invalidateApiCache } from "@/lib/apiClient";
import { renderInShell } from "@/shell/testing";
import { AmcPage } from "./AmcPage";
import * as api from "./api";
import { CategoryPage } from "./CategoryPage";
import { RankedFundTable } from "./components/RankedFundTable";
import { exploreCompareCopy, exploreCopy, exploreWatchlistCopy } from "./exploreCopy";
import compareGolden from "./fixtures/compare.json";
import fixture from "./fixtures/category_funds_flexi.json";
import ScreenerPage from "./ScreenerPage";
import StockFundsPage from "./StockFundsPage";
import type { CompareResult, ListFundRow } from "./types";
import { COMPARE_TRAY_STORAGE_KEY, resetCompareTrayForTests } from "./useCompareTray";
import WatchlistPage from "./WatchlistPage";

beforeEach(() => {
  invalidateApiCache();
  vi.spyOn(api, "getCompare").mockResolvedValue(compareGolden as CompareResult);
  // Every page request fails: the tray must not depend on the page's own data.
  vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockResolvedValue(new Response("{}", { status: 500 })));
});
afterEach(() => {
  invalidateApiCache(); vi.unstubAllGlobals(); vi.restoreAllMocks();
  sessionStorage.clear(); resetCompareTrayForTests();
});
function seedTray(ids: string[]) {
  sessionStorage.setItem(COMPARE_TRAY_STORAGE_KEY, JSON.stringify(ids));
  resetCompareTrayForTests({ rereadStorage: true });
}

const pages: Array<[string, string, string, () => ReactElement, string]> = [
  ["category", "/explore/categories/:categoryKey", "/explore/categories/flexi_cap", () => <CategoryPage />, "ex-cat-page"],
  ["fund house", "/explore/amcs/:amcKey", "/explore/amcs/meridian", () => <AmcPage />, "ex-amc-page"],
  ["screener", "/explore/screener", "/explore/screener", () => <ScreenerPage />, "ex-screen-page"],
  ["watchlist", "/explore/watchlist", "/explore/watchlist", () => <WatchlistPage />, "ex-watch-page"],
  ["stock funds", "/explore/stocks/:isin", "/explore/stocks/INE000A01010", () => <StockFundsPage />, "ex-stock-page"],
];

it.each(pages)("X3-12: the %s list page shows the tray strip at its top", async (_name, route, path, renderPage, pageId) => {
  seedTray(compareGolden.rows.map(row => row.scheme_id).slice(0, 2));
  renderInShell(<Routes><Route path={route} element={renderPage()} /></Routes>, { path });
  const page = await screen.findByTestId(pageId);
  const tray = within(page).getByTestId("ex-compare-tray");
  expect(page.firstElementChild).toBe(tray);
});

it("X3-12: an empty tray draws nothing on a list page", async () => {
  renderInShell(<Routes><Route path="/explore/screener" element={<ScreenerPage />} /></Routes>, { path: "/explore/screener" });
  await screen.findByTestId("ex-screen-page");
  expect(screen.queryByTestId("ex-compare-tray")).toBeNull();
});

it("X3-12: each ranked list row carries a compare toggle named for its fund", () => {
  const rows = fixture.rows as ListFundRow[];
  render(<MemoryRouter><RankedFundTable rows={rows} total={fixture.total} sort={{ key: "ret_3y", dir: "desc" }}
    onSort={vi.fn()} rankVisible={false} scoreVisible={false} idPrefix="ex-cat" /></MemoryRouter>);
  const tableRows = screen.getAllByTestId("ex-cat-row");
  tableRows.forEach((row, index) => {
    expect(within(row).getByTestId("ex-compare-toggle")).toHaveAccessibleName(`${exploreCompareCopy.toggleAdd}, ${rows[index].name}`);
  });
});

it("X2-22: each ranked list row carries the icon watchlist star named for its fund", () => {
  const rows = fixture.rows as ListFundRow[];
  render(<MemoryRouter><RankedFundTable rows={rows} total={fixture.total} sort={{ key: "ret_3y", dir: "desc" }}
    onSort={vi.fn()} rankVisible={false} scoreVisible={false} idPrefix="ex-cat" /></MemoryRouter>);
  screen.getAllByTestId("ex-cat-row").forEach((row, index) => {
    expect(within(row).getByTestId("ex-watch-star")).toHaveAccessibleName(exploreWatchlistCopy.addLabel.replace("{fund}", rows[index].name));
  });
});


it("X2-22: a ranked row's limited-data chip comes from RowLimitedData and the backend's flag codes", () => {
  const base = fixture.rows[0] as ListFundRow;
  const rows: ListFundRow[] = [
    { ...base, scheme_id: "00000000-0000-0000-0000-0000000000f1", data_flags: ["ter", "manager"] },
    { ...base, scheme_id: "00000000-0000-0000-0000-0000000000f2", data_flags: ["aum"] },
  ];
  render(<MemoryRouter><RankedFundTable rows={rows} total={2} sort={{ key: "ret_3y", dir: "desc" }}
    onSort={vi.fn()} rankVisible={false} scoreVisible={false} idPrefix="ex-cat" /></MemoryRouter>);
  const [mapped, unmapped] = screen.getAllByTestId("ex-cat-row");
  const chip = within(mapped).getByTestId("ex-cat-chip-limited");
  fireEvent.focus(within(chip).getByTestId("ex-state-limited"));
  const tip = screen.getByRole("tooltip");
  expect(tip).toHaveTextContent(exploreCopy.states.expenseMissing);
  expect(tip).toHaveTextContent(exploreCopy.states.managerMissing);
  // Owner 8 Dec (X2-21 point 2): a code with no sentence draws nothing.
  expect(within(unmapped).queryByTestId("ex-cat-chip-limited")).toBeNull();
});
