import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { invalidateApiCache } from "@/lib/apiClient";
import { paths } from "@/shell/nav/paths";
import search from "../fixtures/search.json";
import { FundSearchBox } from "./FundSearchBox";

const fetcher = vi.fn<typeof fetch>();

beforeEach(() => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2026-12-07T12:00:00Z"));
  vi.stubGlobal("fetch", fetcher);
});

afterEach(() => {
  cleanup();
  invalidateApiCache();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  fetcher.mockReset();
});

async function advance(ms: number) {
  await act(async () => { await vi.advanceTimersByTimeAsync(ms); });
}

it("re-sends the request when the user backspaces to the debounced text while it was aborted", async () => {
  // First call never resolves until aborted, like a slow network.
  fetcher.mockImplementation((_input, init) => new Promise<Response>((resolve, reject) => {
    const signal = init?.signal;
    if (signal?.aborted) return reject(new DOMException("Aborted", "AbortError"));
    signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")));
    if (fetcher.mock.calls.length > 1) resolve(Response.json(search));
  }));
  render(<MemoryRouter initialEntries={[paths.explore.root()]}><main><FundSearchBox /></main></MemoryRouter>);
  const input = screen.getByRole("combobox");
  fireEvent.focus(input);

  fireEvent.change(input, { target: { value: "ab" } });
  await advance(250);
  expect(fetcher).toHaveBeenCalledTimes(1);

  fireEvent.change(input, { target: { value: "abc" } });
  await advance(100);
  fireEvent.change(input, { target: { value: "ab" } });
  await advance(250);

  expect(fetcher).toHaveBeenCalledTimes(2);
  expect(screen.getByText(search.all_funds[0].name)).toBeInTheDocument();
});
