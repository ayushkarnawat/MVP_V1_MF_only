import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { invalidateApiCache } from "@/lib/apiClient";
import { paths } from "@/shell/nav/paths";
import { exploreCopy } from "../exploreCopy";
import search from "../fixtures/search.json";
import empty from "../fixtures/search_empty.json";
import expanded from "../fixtures/search_with_managers_stocks.json";
import type { FundSearchBoxProps } from "./FundSearchBox.props";
import { FundSearchBox } from "./FundSearchBox";

const fetcher = vi.fn<typeof fetch>();

beforeEach(() => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2026-12-07T12:00:00Z"));
  fetcher.mockReset().mockImplementation(async () => Response.json(search));
  vi.stubGlobal("fetch", fetcher);
});

afterEach(() => {
  cleanup();
  invalidateApiCache();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

function renderBox(props: FundSearchBoxProps = {}, route = paths.explore.root()) {
  return render(<MemoryRouter initialEntries={[route]}><main><FundSearchBox {...props} /></main></MemoryRouter>);
}

function type(query: string) {
  const input = screen.getByRole("combobox");
  fireEvent.focus(input);
  fireEvent.change(input, { target: { value: query } });
  return input;
}

async function advance(ms = 250) {
  await act(async () => { await vi.advanceTimersByTimeAsync(ms); });
}

it("shows only the placeholder when focused with nothing typed", async () => {
  renderBox({ autoFocus: true });
  const input = screen.getByRole("combobox");
  expect(screen.getByTestId("ex-search-box")).toBe(input);
  expect(input).toHaveFocus();
  expect(input).toHaveAttribute("placeholder", exploreCopy.searchPlaceholder);
  expect(input).toHaveValue("");
  expect(input).toHaveAttribute("aria-expanded", "false");
  expect(screen.queryByTestId("ex-search-dropdown")).not.toBeInTheDocument();
  expect(screen.queryByTestId("ex-search-hint")).not.toBeInTheDocument();
  await advance(1000);
  expect(fetcher).not.toHaveBeenCalled();
});

it("waits for a full 250 millisecond pause and sends the typed text", async () => {
  renderBox();
  type("am");
  await advance(200);
  type("amber & growth");
  await advance(249);
  expect(fetcher).not.toHaveBeenCalled();
  await advance(1);
  expect(fetcher).toHaveBeenCalledTimes(1);
  const url = new URL(String(fetcher.mock.calls[0][0]));
  expect(url.pathname).toBe("/explore/search");
  expect(url.searchParams.get("q")).toBe("amber & growth");
});

it("shows the short query hint without making a request below two letters", async () => {
  renderBox();
  type("m");
  await advance(1000);
  expect(screen.getByTestId("ex-search-hint")).toHaveTextContent(exploreCopy.typeMore);
  expect(fetcher).not.toHaveBeenCalled();
});

it("aborts the earlier request as soon as a newer keystroke arrives", async () => {
  fetcher.mockImplementation((_url, options) => new Promise<Response>((_resolve, reject) => {
    options?.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")), { once: true });
  }));
  renderBox();
  type("am");
  await advance();
  const firstSignal = fetcher.mock.calls[0][1]?.signal;
  expect(firstSignal).toBeInstanceOf(AbortSignal);
  expect(firstSignal?.aborted).toBe(false);
  type("amb");
  expect(firstSignal?.aborted).toBe(true);
  expect(fetcher).toHaveBeenCalledTimes(1);
  await advance();
  expect(fetcher).toHaveBeenCalledTimes(2);
  expect(fetcher.mock.calls[1][1]?.signal?.aborted).toBe(false);
  expect(screen.queryByTestId("ex-search-error")).not.toBeInTheDocument();
});

it("ignores an older response that finishes after the newer query", async () => {
  let finishOld: (response: Response) => void = () => { throw new Error("No earlier request"); };
  fetcher.mockImplementationOnce(() => new Promise<Response>(resolve => { finishOld = resolve; }))
    .mockImplementationOnce(async () => Response.json(empty));
  renderBox();
  type("amber");
  await advance();
  type("zzq");
  await advance();
  expect(screen.getByTestId("ex-search-empty")).toHaveTextContent(exploreCopy.noFunds("zzq"));
  await act(async () => { finishOld(Response.json(search)); });
  expect(screen.getByTestId("ex-search-empty")).toHaveTextContent(exploreCopy.noFunds("zzq"));
  expect(screen.queryByText(search.all_funds[0].name)).not.toBeInTheDocument();
});

it("shows the no results text and help without result rows", async () => {
  fetcher.mockImplementation(async () => Response.json(empty));
  renderBox();
  type("zzq");
  await advance();
  const message = screen.getByTestId("ex-search-empty");
  expect(message).toHaveTextContent(exploreCopy.noFunds("zzq"));
  expect(message).toHaveTextContent(exploreCopy.searchEmptyHelp);
  expect(screen.queryAllByRole("option")).toHaveLength(0);
});

it("shows the error and retries the same query while keeping typing available", async () => {
  fetcher.mockImplementationOnce(async () => Response.json({ detail: "unavailable" }, { status: 503 }));
  renderBox();
  const input = type("amber");
  await advance();
  const error = screen.getByTestId("ex-search-error");
  expect(error).toHaveTextContent(exploreCopy.searchError);
  expect(error).toHaveTextContent(exploreCopy.searchErrorHelp);
  expect(input).toBeEnabled();
  fireEvent.click(screen.getByRole("button", { name: exploreCopy.searchRetry }));
  await advance();
  expect(fetcher).toHaveBeenCalledTimes(2);
  expect(new URL(String(fetcher.mock.calls[1][0])).searchParams.get("q")).toBe("amber");
  expect(screen.queryByTestId("ex-search-error")).not.toBeInTheDocument();
  expect(screen.getByText(search.all_funds[0].name)).toBeInTheDocument();
  type("flexi");
  await advance();
  expect(new URL(String(fetcher.mock.calls[2][0])).searchParams.get("q")).toBe("flexi");
});

it("shows the same dropdown when typing on the Explore home", async () => {
  renderBox({}, paths.explore.root());
  type("flexi");
  await advance();
  const dropdown = screen.getByTestId("ex-search-dropdown");
  expect(dropdown).toBe(screen.getByRole("listbox"));
  expect(within(dropdown).getByText(search.all_funds[0].name)).toBeInTheDocument();
  expect(within(dropdown).getByText(exploreCopy.allFunds)).toBeInTheDocument();
});

it("uses the supplied initial query on a fund page", async () => {
  renderBox({ initialQuery: "amber", autoFocus: true }, paths.explore.fund(search.all_funds[0].scheme_id));
  expect(screen.getByRole("combobox")).toHaveValue("amber");
  await advance();
  expect(screen.getByText(search.all_funds[0].name)).toBeInTheDocument();
});

it("connects the listbox and moves the active option with arrow keys", async () => {
  fetcher.mockImplementation(async () => Response.json({ ...search, your_funds: expanded.your_funds, total_matches: 2 }));
  renderBox();
  const input = type("fund");
  await advance();
  const list = screen.getByRole("listbox");
  const options = within(list).getAllByRole("option");
  expect(input).toHaveAttribute("aria-controls", list.id);
  expect(input).toHaveAttribute("aria-expanded", "true");
  for (const hint of [exploreCopy.moveHint, exploreCopy.openHint, exploreCopy.closeHint]) {
    expect(screen.getByText(hint)).toBeInTheDocument();
  }
  fireEvent.keyDown(input, { key: "Home" });
  expect(options[0].id).not.toBe("");
  expect(input).toHaveAttribute("aria-activedescendant", options[0].id);
  fireEvent.keyDown(input, { key: "ArrowDown" });
  expect(input).toHaveAttribute("aria-activedescendant", options[1].id);
  fireEvent.keyDown(input, { key: "ArrowDown" });
  expect(input).toHaveAttribute("aria-activedescendant", options[0].id);
  fireEvent.keyDown(input, { key: "ArrowUp" });
  expect(input).toHaveAttribute("aria-activedescendant", options[1].id);
  fireEvent.keyDown(input, { key: "End" });
  expect(input).toHaveAttribute("aria-activedescendant", options[1].id);
});

it("opens the selected fund route on Enter", async () => {
  const onNavigate = vi.fn();
  renderBox({ onNavigate });
  const input = type("amber");
  await advance();
  fireEvent.keyDown(input, { key: "Home" });
  fireEvent.keyDown(input, { key: "Enter" });
  expect(onNavigate).toHaveBeenCalledExactlyOnceWith(paths.explore.fund(search.all_funds[0].scheme_id));
});

it("opens the first fund row on Enter with no row selected and never the placeholder search page", async () => {
  const onNavigate = vi.fn();
  renderBox({ onNavigate });
  const input = type("amber");
  await advance();
  fireEvent.keyDown(input, { key: "Enter" });
  expect(onNavigate).toHaveBeenCalledExactlyOnceWith(paths.explore.fund(search.all_funds[0].scheme_id));
});

it("does nothing on Enter when there is no fund row to open", async () => {
  const onNavigate = vi.fn();
  fetcher.mockImplementation(async () => Response.json(empty));
  renderBox({ onNavigate });
  const input = type("zzq");
  await advance();
  fireEvent.keyDown(input, { key: "Enter" });
  expect(onNavigate).not.toHaveBeenCalled();
});

it("keeps hint, error and Retry outside the listbox in a status region", async () => {
  fetcher.mockImplementationOnce(async () => Response.json({ detail: "unavailable" }, { status: 503 }));
  renderBox();
  const input = type("amber");
  await advance();
  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  const retry = screen.getByRole("button", { name: exploreCopy.searchRetry });
  expect(retry.closest('[role="status"]')).not.toBeNull();
  fireEvent.keyDown(input, { key: "Tab" });
  expect(screen.getByRole("button", { name: exploreCopy.searchRetry })).toBeInTheDocument();
});

it("announces the singular and plural counts, the error and the empty state", async () => {
  fetcher.mockImplementation(async () => Response.json({ ...search, total_matches: 1 }));
  renderBox();
  type("amber");
  await advance();
  const live = () => document.querySelector('[aria-live="polite"]');
  expect(live()).toHaveTextContent(exploreCopy.searchResultsCountOne);
  type("ambe");
  fetcher.mockImplementation(async () => Response.json({ ...search, total_matches: 7 }));
  await advance();
  expect(live()).toHaveTextContent("7 results");
  fetcher.mockImplementation(async () => Response.json(empty));
  type("zzq");
  await advance();
  expect(live()).toHaveTextContent(exploreCopy.noFunds("zzq"));
  fetcher.mockImplementation(async () => Response.json({ detail: "x" }, { status: 503 }));
  type("zzqq");
  await advance();
  expect(live()).toHaveTextContent(exploreCopy.searchError);
});

it("closes on Escape and keeps the typed text without navigating", async () => {
  const onNavigate = vi.fn();
  renderBox({ onNavigate });
  const input = type("amber");
  await advance();
  expect(screen.getByRole("listbox")).toBeInTheDocument();
  fireEvent.keyDown(input, { key: "Escape" });
  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  expect(input).toHaveAttribute("aria-expanded", "false");
  expect(input).not.toHaveAttribute("aria-activedescendant");
  expect(input).toHaveValue("amber");
  expect(onNavigate).not.toHaveBeenCalled();
});

it("lets Tab leave the control without selecting a fund", async () => {
  const onNavigate = vi.fn();
  renderBox({ onNavigate });
  const input = type("amber");
  await advance();
  fireEvent.keyDown(input, { key: "Tab" });
  fireEvent.blur(input, { relatedTarget: document.body });
  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  expect(onNavigate).not.toHaveBeenCalled();
});

it("opens the stock page from a stock row", async () => {
  fetcher.mockImplementation(async () => Response.json(expanded));
  const onNavigate = vi.fn();
  renderBox({ onNavigate });
  type("sample");
  await advance();
  fireEvent.click(within(screen.getByTestId("ex-search-group-stocks")).getByRole("option"));
  expect(onNavigate).toHaveBeenCalledExactlyOnceWith(paths.explore.stock(expanded.stocks[0].isin));
});

it("never navigates from inert fund house or manager rows", async () => {
  fetcher.mockImplementation(async () => Response.json(expanded));
  const onNavigate = vi.fn();
  renderBox({ onNavigate });
  const input = type("sample");
  await advance();
  for (const key of ["fund_houses", "managers"]) {
    const option = within(screen.getByTestId(`ex-search-group-${key}`)).getByRole("option");
    expect(option).toHaveAttribute("aria-disabled", "true");
    fireEvent.click(option);
    fireEvent.keyDown(option, { key: "Enter" });
  }
  expect(onNavigate).not.toHaveBeenCalled();
  // Keyboard traversal may skip inert rows or announce them, but must never open one.
  const options = screen.getAllByRole("option");
  fireEvent.keyDown(input, { key: "Home" });
  for (let index = 0; index < options.length; index += 1) {
    const active = document.getElementById(input.getAttribute("aria-activedescendant") ?? "");
    if (active?.getAttribute("aria-disabled") === "true") {
      fireEvent.keyDown(input, { key: "Enter" });
      expect(onNavigate).not.toHaveBeenCalled();
    }
    fireEvent.keyDown(input, { key: "ArrowDown" });
  }
});

it("clears the input and closes results without another request", async () => {
  renderBox();
  const input = type("amber");
  await advance();
  fireEvent.click(screen.getByTestId("ex-search-clear"));
  expect(input).toHaveValue("");
  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  await advance();
  expect(fetcher).toHaveBeenCalledTimes(1);
});

it("announces the result count politely", async () => {
  renderBox();
  type("amber");
  await advance();
  const live = document.querySelector('[aria-live="polite"]');
  expect(live).not.toBeNull();
  expect(live).toHaveTextContent(search.total_matches === 1 ? exploreCopy.searchResultsCountOne : exploreCopy.searchResultsCount.replace("{count}", String(search.total_matches)));
});

it("never renders score rank or report card content in the dropdown", async () => {
  fetcher.mockImplementation(async () => Response.json({ ...expanded, score: "91", rank: "777", report_card: "hidden", all_funds: expanded.all_funds.map(row => ({ ...row, score: "91", rank: "777", report_card: "hidden" })) }));
  renderBox();
  type("sample");
  await advance();
  const dropdown = screen.getByTestId("ex-search-dropdown");
  expect(dropdown).not.toHaveTextContent(/score|rank|report[ _-]?card|hidden/i);
  expect(dropdown).not.toHaveTextContent(/91|777/);
  expect(dropdown.querySelector('[data-testid*="score"], [data-testid*="rank"], [data-testid*="report-card"]')).toBeNull();
});

it.each([
  ["placeholder", exploreCopy.searchPlaceholder, "Search a fund, fund house or ISIN…"],
  ["short query hint", exploreCopy.typeMore, "Type at least 2 letters to search."],
  ["empty help", exploreCopy.searchEmptyHelp, "Try the fund house name, the fund name, or an ISIN such as INF…"],
  ["error", exploreCopy.searchError, "Search is unavailable."],
  ["error help", exploreCopy.searchErrorHelp, "You can keep typing."],
  ["retry", exploreCopy.searchRetry, "Try again."],
  ["move hint", exploreCopy.moveHint, "↑↓ move"],
  ["open hint", exploreCopy.openHint, "Enter open"],
  ["close hint", exploreCopy.closeHint, "Esc close"],
])("keeps the %s wording verbatim", (_name, actual, expected) => {
  expect(actual).toBe(expected);
});

it("keeps the no results wording verbatim", () => {
  expect(exploreCopy.noFunds("zzq")).toBe("No funds match “zzq”.");
});

it("keeps the no held funds wording verbatim", () => {
  expect(exploreCopy.noHeldFunds("nw flexi")).toBe("You do not hold any funds matching “nw flexi”.");
});
