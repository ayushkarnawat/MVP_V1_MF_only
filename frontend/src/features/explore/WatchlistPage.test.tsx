import { fireEvent, screen, within, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import WatchlistPage from "./WatchlistPage";
import { useWatchlist } from "./useWatchlist";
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
  expect(notice).toHaveTextContent(exploreCopy.states.staleNotice.replace("{date}", formatDate("2026-11-04")));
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
  expect(screen.queryByRole("button", { name: /Note|Compare|Report|Month|Ask about this fund/i })).toBeNull();
  expect(screen.queryByRole("link", { name: /Note|Compare|Report|Month|Ask about this fund/i })).toBeNull();
  expect(screen.queryByText(/Compare selected|Compare tray|Download PDF report|Ask about this fund|✎ Note|Month:/i)).toBeNull();
  expect(container.querySelector('[data-testid^="ex-score-"], [data-testid^="ex-rank-"]')).toBeNull();
  expect(screen.getByTestId("ex-watch-page")).not.toHaveTextContent(/\b(?:score|rank)\b/i);
});
