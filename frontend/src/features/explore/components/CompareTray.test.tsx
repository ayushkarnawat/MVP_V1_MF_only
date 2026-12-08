import { fireEvent, renderHook, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import * as api from "../api";
import { COMPARE_TRAY_STORAGE_KEY, resetCompareTrayForTests, useCompareTray } from "../useCompareTray";
import { exploreCompareCopy as copy } from "../exploreCopy";
import type { CompareResult } from "../types";
import golden from "../fixtures/compare.json";
import { CompareTray } from "./CompareTray";

const fill = (template: string, values: Record<string, string>) => template.replace(/\{(\w+)\}/g, (_, key: string) => values[key]);
const ids = golden.rows.map(row => row.scheme_id);
function seed(selected: string[]) { sessionStorage.setItem(COMPARE_TRAY_STORAGE_KEY, JSON.stringify(selected)); resetCompareTrayForTests({ rereadStorage: true }); }
beforeEach(() => { vi.spyOn(api, "getCompare").mockResolvedValue(golden as CompareResult); });
afterEach(() => { vi.restoreAllMocks(); resetCompareTrayForTests(); });
it("shows three named pills a live count and a link to the tray href", async () => {
  seed(ids); renderInShell(<CompareTray />); const hook = renderHook(useCompareTray);
  expect(screen.getByRole("region", { name: (n: string) => n === copy.trayTitle })).toBe(screen.getByTestId("ex-compare-tray"));
  expect(screen.getByTestId("ex-compare-tray-count")).toHaveTextContent(fill(copy.trayCount, { n: "3" }));
  expect(screen.getByTestId("ex-compare-tray-count").closest('[aria-live="polite"]')).not.toBeNull();
  await waitFor(() => expect(screen.getAllByTestId("ex-compare-tray-chip").map(chip => chip.textContent)).toEqual(golden.rows.map(row => `${row.name} ×`)));
  expect(vi.mocked(api.getCompare).mock.calls.map(call => call[0])).toEqual([ids]);
  expect(screen.getByRole("link", { name: (n: string) => n === copy.trayGo })).toHaveAttribute("href", hook.result.current.href);
  expect(hook.result.current.href).toBe(`/explore/compare?ids=${ids.join(",")}`);
  for (const label of ["Download PDF report", "Month", "Ask about this fund", "Watchlist and report"]) expect(screen.queryByText(label)).toBeNull();
});
it("shows one of three with a disabled nonlink go control described by the hint", async () => {
  seed(ids.slice(0, 1)); renderInShell(<CompareTray />); await screen.findByRole("button", { name: (n: string) => n === fill(copy.trayRemove, { name: golden.rows[0].name }) });
  expect(screen.getByTestId("ex-compare-tray-count")).toHaveTextContent(fill(copy.trayCount, { n: "1" }));
  const go = screen.getByTestId("ex-compare-tray-go"); expect(go).toHaveAttribute("aria-disabled", "true"); expect(go).not.toHaveAttribute("href"); expect(go).not.toHaveRole("link");
  expect(go).toHaveAccessibleDescription(copy.trayNeedTwo); expect(go).toHaveAttribute("aria-describedby", screen.getByTestId("ex-compare-tray-hint").id);
});
it("renders nothing and fetches nothing for an empty tray", () => {
  seed([]); const view = renderInShell(<CompareTray />); expect(view.container).toBeEmptyDOMElement(); expect(api.getCompare).not.toHaveBeenCalled();
});
it("removes a pill updates the strip and resolves names once per ids change", async () => {
  seed(ids); renderInShell(<CompareTray />);
  fireEvent.click(await screen.findByRole("button", { name: (n: string) => n === fill(copy.trayRemove, { name: golden.rows[1].name }) }));
  await waitFor(() => expect(screen.getAllByTestId("ex-compare-tray-chip")).toHaveLength(2));
  expect(screen.getByTestId("ex-compare-tray-count")).toHaveTextContent(fill(copy.trayCount, { n: "2" }));
  expect(screen.getByRole("link", { name: (n: string) => n === copy.trayGo })).toHaveAttribute("href", `/explore/compare?ids=${ids[0]},${ids[2]}`);
  await waitFor(() => expect(vi.mocked(api.getCompare).mock.calls.map(call => call[0])).toEqual([ids, [ids[0], ids[2]]]));
  expect(JSON.parse(sessionStorage.getItem(COMPARE_TRAY_STORAGE_KEY)!)).toEqual([ids[0], ids[2]]);
});
it("uses Selected fund on a name failure and still allows removal and comparison", async () => {
  seed(ids); vi.mocked(api.getCompare).mockRejectedValue(new Error("names unavailable")); renderInShell(<CompareTray />);
  await waitFor(() => expect(api.getCompare).toHaveBeenCalledTimes(1));
  const chips = screen.getAllByTestId("ex-compare-tray-chip"); expect(chips).toHaveLength(3);
  chips.forEach(chip => expect(chip).toHaveTextContent(`${copy.trayFallbackName} ×`)); fireEvent.click(chips[0]);
  await waitFor(() => expect(screen.getAllByTestId("ex-compare-tray-chip")).toHaveLength(2));
  expect(screen.getByRole("link", { name: (n: string) => n === copy.trayGo })).toHaveAttribute("href", `/explore/compare?ids=${ids.slice(1).join(",")}`);
});
it("keeps focus after removing a chip: next chip, else previous, then the page heading when empty", async () => {
  seed(ids); renderInShell(<><h1>Page</h1><CompareTray /></>);
  const chips = () => screen.getAllByTestId("ex-compare-tray-chip");
  fireEvent.click((await screen.findAllByTestId("ex-compare-tray-chip"))[1]);
  await waitFor(() => expect(chips()).toHaveLength(2));
  expect(document.activeElement).toBe(chips()[1]);
  fireEvent.click(chips()[1]);
  await waitFor(() => expect(chips()).toHaveLength(1));
  expect(document.activeElement).toBe(chips()[0]);
  fireEvent.click(chips()[0]);
  await waitFor(() => expect(screen.queryByTestId("ex-compare-tray")).not.toBeInTheDocument());
  expect(document.activeElement).toBe(screen.getByRole("heading", { level: 1 }));
});
it("does not add a heading before the page h1", async () => {
  seed(ids); renderInShell(<CompareTray />);
  await screen.findAllByTestId("ex-compare-tray-chip");
  expect(screen.queryByRole("heading")).toBeNull();
});
