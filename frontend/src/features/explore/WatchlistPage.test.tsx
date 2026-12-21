import { fireEvent, screen, within, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import WatchlistPage from "./WatchlistPage";
import { useWatchlist } from "./useWatchlist";
import { Route, Routes } from "react-router";
import { afterEach } from "vitest";
import { COMPARE_TRAY_STORAGE_KEY, resetCompareTrayForTests } from "./useCompareTray";
import { paths } from "@/shell/nav/paths";
import type { UseWatchlistResult } from "./useWatchlist.props";
import { exploreWatchlistCopy as copy, exploreCopy } from "./exploreCopy";
import { formatDate } from "./exploreFormat";
import four from "./fixtures/watchlist_four.json";
import stale from "./fixtures/watchlist_stale.json";
import empty from "./fixtures/watchlist_empty.json";

vi.mock("./useWatchlist", () => ({ useWatchlist: vi.fn() }));
let state: UseWatchlistResult;
const retry = vi.fn(), remove = vi.fn(), setAlerts = vi.fn();
beforeEach(() => {
  vi.clearAllMocks();
  state = { status: "ready", rows: four.rows, has: id => state.rows.some(r => r.scheme_id === id), add: vi.fn(), remove, setAlerts, retry, error: null };
  vi.mocked(useWatchlist).mockImplementation(() => state);
});
afterEach(() => { sessionStorage.clear(); resetCompareTrayForTests(); });
function seedTray(ids: string[]) {
  sessionStorage.setItem(COMPARE_TRAY_STORAGE_KEY, JSON.stringify(ids));
  resetCompareTrayForTests({ rereadStorage: true });
}
function mount() { return renderInShell(<WatchlistPage />, { path: "/explore/watchlist" }); }
it("shows four funds with the newest price date and no footnote (owner 8 Dec: the alerts sentence is dropped)", () => {
  mount();
  expect(screen.getByTestId("ex-watch-title")).toHaveTextContent(copy.title);
  expect(screen.getByTestId("ex-watch-crumb")).toHaveTextContent(copy.explore);
  expect(screen.getByTestId("ex-watch-subtitle")).toHaveTextContent(copy.subtitle.replace("{count}", "4").replace("{date}", formatDate(four.rows[0].nav_date)));
  expect(screen.getByTestId("ex-watch-subtitle")).not.toHaveTextContent(formatDate(four.as_of));
  expect(screen.getAllByTestId("ex-watch-row")).toHaveLength(4);
  expect(screen.getByTestId("ex-watch-table")).toHaveRole("table");
  for (const key of ["fund", "nav", "return1y", "return3y", "cost", "changed", "alerts"] as const) expect(screen.getByRole("columnheader", { name: (n: string) => n === copy[key] })).toBeVisible();
  for (const header of screen.getAllByRole("columnheader")) expect(header).toHaveAttribute("scope", "col");
  expect(screen.queryByTestId("ex-watch-note")).toBeNull();
});
it("sends switch changes through the watchlist store", () => {
  mount(); fireEvent.click(screen.getAllByTestId("ex-watch-alerts")[0]);
  expect(setAlerts).toHaveBeenCalledExactlyOnceWith(four.rows[0].scheme_id, false);
});
it("shows a failed write with its reverted alerts state", () => {
  state.error = copy.error;
  mount();
  expect(screen.getByTestId("ex-watch-error")).toHaveTextContent(copy.error);
  expect(screen.getByTestId("ex-watch-error")).toHaveRole("status");
  expect(screen.getAllByTestId("ex-watch-alerts")[0]).toHaveAttribute("aria-checked", "true");
});
it("moves focus to the next switch after removing a row", async () => {
  const view = mount();
  const button = screen.getAllByTestId("ex-watch-remove")[0]; button.focus(); fireEvent.click(button);
  expect(remove).toHaveBeenCalledExactlyOnceWith(four.rows[0].scheme_id);
  state = { ...state, rows: four.rows.slice(1) }; view.rerender(<WatchlistPage />);
  await waitFor(() => expect(screen.getAllByTestId("ex-watch-alerts")[0]).toHaveFocus());
});
it("moves focus to the title after removing the last row", async () => {
  state.rows = four.rows.slice(0, 1);
  const view = mount();
  const button = screen.getByTestId("ex-watch-remove"); button.focus(); fireEvent.click(button);
  state = { ...state, rows: [] }; view.rerender(<WatchlistPage />);
  await waitFor(() => expect(screen.getByTestId("ex-watch-title")).toHaveFocus());
});
it("shows the stale notice above the table using the oldest available price date", () => {
  state.rows = [stale.rows[0], { ...four.rows[1], nav_date: "2026-11-04" }];
  mount();
  const notice = screen.getByTestId("ex-state-stale");
  expect(notice).toHaveTextContent(exploreCopy.states.staleNotice.replace("{date}", "4 Nov 2026"));
  expect(notice.compareDocumentPosition(screen.getByTestId("ex-watch-table")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});
it("shows the empty state without a table", () => {
  state.rows = empty.rows; mount();
  const block = screen.getByTestId("ex-watch-empty");
  expect(block).toHaveTextContent(copy.emptyTitle); expect(block).toHaveTextContent(copy.emptyDescription);
  expect(screen.queryByTestId("ex-watch-table")).toBeNull();
});
it.each(["loading", "error", "unavailable"] as const)("keeps the title while the list is %s", status => {
  state = { ...state, status, rows: [] }; mount();
  expect(screen.getByTestId("ex-watch-title")).toHaveTextContent(copy.title);
  if (status === "loading") expect(screen.getByRole("status")).toBeVisible();
  if (status === "unavailable") expect(screen.getByTestId("section-unavailable")).toBeVisible();
  if (status === "error") { fireEvent.click(within(screen.getByRole("alert")).getByRole("button")); expect(retry).toHaveBeenCalledOnce(); }
});
it("has no deferred controls scores or stored ranks", () => {
  const { container } = mount();
  // Owner 8 Dec (decision 15): "Compare selected" is now built; the rest stay deferred.
  expect(screen.queryByRole("button", { name: /Note|Report|Month|Ask about this fund/i })).toBeNull();
  expect(screen.queryByRole("link", { name: /Note|Report|Month|Ask about this fund/i })).toBeNull();
  expect(screen.queryByText(/Download PDF report|Ask about this fund|✎ Note|Month:/i)).toBeNull();
  expect(container.querySelector('[data-testid^="ex-score-"], [data-testid^="ex-rank-"]')).toBeNull();
  expect(screen.getByTestId("ex-watch-page")).not.toHaveTextContent(/\b(?:score|rank)\b/i);
});
it("S27: Compare selected shows the tray count and is disabled below two funds (owner 8 Dec)", () => {
  seedTray([four.rows[0].scheme_id]);
  mount();
  const button = screen.getByTestId("ex-watch-compare");
  expect(button).toHaveTextContent(copy.compareSelected.replace("{count}", "1"));
  expect(button).toHaveRole("button");
  expect(button).toHaveAttribute("aria-disabled", "true");
});
it("S27: Compare selected reads 0 of 3 with an empty tray", () => {
  mount();
  expect(screen.getByTestId("ex-watch-compare")).toHaveTextContent(copy.compareSelected.replace("{count}", "0"));
  expect(screen.getByTestId("ex-watch-compare")).toHaveAttribute("aria-disabled", "true");
});
it("S27: Compare selected opens the compare page with the tray's funds", async () => {
  const ids = [four.rows[0].scheme_id, four.rows[1].scheme_id];
  seedTray(ids);
  renderInShell(<Routes>
    <Route path="/explore/watchlist" element={<WatchlistPage />} />
    <Route path="/explore/compare" element={<div data-testid="compare-landed" />} />
  </Routes>, { path: "/explore/watchlist" });
  const link = screen.getByTestId("ex-watch-compare");
  expect(link).toHaveTextContent(copy.compareSelected.replace("{count}", "2"));
  expect(link).toHaveAttribute("href", paths.explore.compare(ids));
  expect(link).not.toHaveAttribute("aria-disabled");
  fireEvent.click(link);
  expect(await screen.findByTestId("compare-landed")).toBeInTheDocument();
});
it("names the watchlist table after the page heading", () => {
  mount();
  expect(screen.getByTestId("ex-watch-table")).toHaveAccessibleName(screen.getByTestId("ex-watch-title").textContent ?? "");
});

it("ticking_two_rows_enables_compare_and_links_to_tray_href", () => {
  mount();
  const checks = screen.getAllByTestId("ex-watch-compare-check");
  fireEvent.click(checks[0]);
  expect(screen.getByTestId("ex-watch-compare")).toHaveAttribute("aria-disabled", "true");
  fireEvent.click(checks[1]);
  const link = screen.getByTestId("ex-watch-compare");
  expect(link).not.toHaveAttribute("aria-disabled");
  expect(link).toHaveAttribute("href", paths.explore.compare([four.rows[0].scheme_id, four.rows[1].scheme_id]));
});

it("third_tick_allowed_fourth_blocked_with_existing_full_state", () => {
  mount();
  const checks = screen.getAllByTestId("ex-watch-compare-check");
  fireEvent.click(checks[0]);
  fireEvent.click(checks[1]);
  fireEvent.click(checks[2]);
  expect(checks[2]).toBeChecked();
  expect(checks[3]).toBeDisabled();
  expect(checks[3]).toHaveAttribute("title", "Compare is full");
});

it("unticking_removes_from_tray", () => {
  mount();
  const checks = screen.getAllByTestId("ex-watch-compare-check");
  fireEvent.click(checks[0]);
  fireEvent.click(checks[1]);
  expect(screen.getByTestId("ex-watch-compare")).not.toHaveAttribute("aria-disabled");
  fireEvent.click(checks[1]);
  expect(checks[1]).not.toBeChecked();
  expect(screen.getByTestId("ex-watch-compare")).toHaveAttribute("aria-disabled", "true");
});

it("checkbox_state_matches_tray_after_reload", () => {
  seedTray([four.rows[0].scheme_id, four.rows[2].scheme_id]);
  mount();
  const checks = screen.getAllByTestId("ex-watch-compare-check");
  expect(checks[0]).toBeChecked();
  expect(checks[1]).not.toBeChecked();
  expect(checks[2]).toBeChecked();
  expect(checks[3]).not.toBeChecked();
});
