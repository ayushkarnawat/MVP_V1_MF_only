import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { useState } from "react";
import { WatchStar } from "./WatchStar";
import { useWatchlist } from "../useWatchlist";
import type { UseWatchlistResult } from "../useWatchlist.props";
import { exploreWatchlistCopy as copy } from "../exploreCopy";
import four from "../fixtures/watchlist_four.json";

vi.mock("../useWatchlist", () => ({ useWatchlist: vi.fn() }));
const row = four.rows[0];
const add = vi.fn(), remove = vi.fn();
let state: UseWatchlistResult;
beforeEach(() => {
  vi.clearAllMocks();
  state = { status: "ready", rows: [], has: () => false, add, remove, setAlerts: vi.fn(), error: null, retry: vi.fn() };
  vi.mocked(useWatchlist).mockImplementation(() => state);
});
it("shows the unstarred pill", () => {
  render(<WatchStar schemeId={row.scheme_id} fundName={row.name} />);
  expect(screen.getByTestId("ex-watch-star")).toHaveTextContent(copy.add);
  expect(screen.getByTestId("ex-watch-star")).toHaveAttribute("aria-pressed", "false");
});
it("shows the starred pill", () => {
  state.has = () => true;
  render(<WatchStar schemeId={row.scheme_id} fundName={row.name} />);
  expect(screen.getByTestId("ex-watch-star")).toHaveTextContent(copy.inWatchlist);
  expect(screen.getByTestId("ex-watch-star")).toHaveAttribute("aria-pressed", "true");
});
it.each([false, true])("calls add without an alerts flag or removes when held in watchlist is %s", present => {
  state.has = () => present;
  render(<WatchStar schemeId={row.scheme_id} fundName={row.name} />);
  fireEvent.click(screen.getByTestId("ex-watch-star"));
  expect(present ? remove : add).toHaveBeenCalledExactlyOnceWith(row.scheme_id);
});
it("shows the icon star with a full accessible name", () => {
  const { rerender } = render(<WatchStar schemeId={row.scheme_id} fundName={row.name} variant="icon" />);
  expect(screen.getByTestId("ex-watch-star")).toHaveAccessibleName(copy.addLabel.replace("{fund}", row.name));
  expect(screen.getByTestId("ex-watch-star").textContent?.trim()).toBe(copy.add.charAt(0));
  state.has = () => true;
  rerender(<WatchStar schemeId={row.scheme_id} fundName={row.name} variant="icon" />);
  expect(screen.getByTestId("ex-watch-star")).toHaveAccessibleName(copy.removeLabel.replace("{fund}", row.name));
  expect(screen.getByTestId("ex-watch-star").textContent?.trim()).toBe(copy.inWatchlist.charAt(0));
});
it("shows an inline status after an optimistic star change reverts", async () => {
  function Host() {
    const [present, setPresent] = useState(false);
    const [error, setError] = useState<string | null>(null);
    vi.mocked(useWatchlist).mockReturnValue({ ...state, has: () => present, error,
      add: async () => { setPresent(true); await Promise.resolve(); setPresent(false); setError(copy.error); },
    });
    return <WatchStar schemeId={row.scheme_id} fundName={row.name} />;
  }
  render(<Host />);
  fireEvent.click(screen.getByTestId("ex-watch-star"));
  await waitFor(() => expect(screen.getByTestId("ex-watch-error")).toHaveTextContent(copy.error));
  expect(screen.getByTestId("ex-watch-star")).toHaveAttribute("aria-pressed", "false");
  expect(screen.getByTestId("ex-watch-error")).toHaveRole("status");
});
