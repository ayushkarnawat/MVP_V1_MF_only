import { fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { useLocation } from "react-router";
import { renderInShell } from "@/shell/testing";
import * as api from "../api";
import { exploreCopy, exploreCompareCopy as copy } from "../exploreCopy";
import { searchSchema, type SearchResult } from "../types";
import search from "../fixtures/search.json";
import compare from "../fixtures/compare.json";
import { CompareAddFund } from "./CompareAddFund";

let currentLocation = "";
function LocationProbe() { const { pathname, search } = useLocation(); currentLocation = pathname + search; return <output data-testid="probe">{pathname + search}</output>; }
const payload = structuredClone(search) as SearchResult;
const first = { ...payload.all_funds[0], held: true };
const second = { ...payload.all_funds[0], scheme_id: compare.rows[1].scheme_id, name: compare.rows[1].name };
payload.your_funds = [first]; payload.all_funds = [first, second]; payload.total_matches = 2;
function setup(selectedIds: readonly string[] = [], full = false) {
  const onAdd = vi.fn();
  const view = renderInShell(<><CompareAddFund selectedIds={selectedIds} full={full} onAdd={onAdd} /><LocationProbe /></>, { path: "/explore/compare?ids=a" });
  return { ...view, onAdd };
}
async function type(query = "am") {
  const input = screen.getByRole("combobox"); fireEvent.focus(input); fireEvent.change(input, { target: { value: query } });
  return input;
}
beforeEach(() => { expect(searchSchema.check(payload, "payload")).toEqual([]); vi.spyOn(api, "searchFunds").mockResolvedValue(payload); });
afterEach(() => { expect(currentLocation).toBe("/explore/compare?ids=a"); vi.restoreAllMocks(); });
it("lists your funds before all funds removes duplicate ids and marks Added rows disabled", async () => {
  setup([first.scheme_id]); await type(); const options = await screen.findAllByRole("option");
  expect(options).toHaveLength(2); expect(options[0]).toHaveTextContent(first.name); expect(options[1]).toHaveTextContent(second.name);
  expect(options[0]).toHaveTextContent(copy.added); expect(options[0]).toHaveAttribute("aria-disabled", "true");
  expect(options[1]).toHaveTextContent(copy.add); expect(screen.getByText(exploreCopy.funds)).toBeVisible();
  expect(screen.queryByText(exploreCopy.fundManagers)).toBeNull(); expect(screen.queryByText(exploreCopy.stocks)).toBeNull();
});
it("adds an enabled row by click and never activates an Added row", async () => {
  const { onAdd } = setup([first.scheme_id]); await type(); const options = await screen.findAllByRole("option");
  fireEvent.click(options[0]); expect(onAdd).not.toHaveBeenCalled(); fireEvent.click(options[1]); expect(onAdd).toHaveBeenCalledExactlyOnceWith(second.scheme_id);
});
it("supports Down Up Home End Enter and Escape with an active descendant", async () => {
  const { onAdd } = setup(); const input = await type(); const options = await screen.findAllByRole("option");
  expect(input).toHaveAttribute("aria-expanded", "true"); expect(input).toHaveAttribute("aria-controls", screen.getByRole("listbox").id);
  fireEvent.keyDown(input, { key: "Home" }); expect(input).toHaveAttribute("aria-activedescendant", options[0].id);
  fireEvent.keyDown(input, { key: "ArrowDown" }); expect(input).toHaveAttribute("aria-activedescendant", options[1].id);
  fireEvent.keyDown(input, { key: "ArrowUp" }); expect(input).toHaveAttribute("aria-activedescendant", options[0].id);
  fireEvent.keyDown(input, { key: "End" }); expect(input).toHaveAttribute("aria-activedescendant", options[1].id);
  fireEvent.keyDown(input, { key: "Enter" }); expect(onAdd).toHaveBeenCalledExactlyOnceWith(second.scheme_id);
  fireEvent.keyDown(input, { key: "Escape" }); expect(screen.queryByRole("listbox")).toBeNull(); expect(input).toHaveAttribute("aria-expanded", "false");
});
it("skips Added rows on keyboard activation", async () => {
  const { onAdd } = setup([first.scheme_id]); const input = await type(); await screen.findAllByRole("option");
  fireEvent.keyDown(input, { key: "Home" }); fireEvent.keyDown(input, { key: "Enter" });
  expect(onAdd).not.toHaveBeenCalledWith(first.scheme_id);
  expect(onAdd).toHaveBeenCalledExactlyOnceWith(second.scheme_id);
});
it("shows the short query hint without a request", async () => {
  setup(); await type("a"); expect(await screen.findByText(exploreCopy.typeMore)).toBeVisible(); expect(api.searchFunds).not.toHaveBeenCalled();
});
it("shows the existing no match message", async () => {
  vi.mocked(api.searchFunds).mockResolvedValue({ ...payload, your_funds: [], all_funds: [], total_matches: 0 }); setup(); await type();
  expect(await screen.findByText(exploreCopy.noFunds("am"))).toBeVisible();
});
it("shows the existing search error on rejection", async () => {
  vi.mocked(api.searchFunds).mockRejectedValue(new Error("unavailable")); setup(); await type(); expect(await screen.findByText(exploreCopy.searchError)).toBeVisible();
});
it("prevents opening at capacity and explains the three fund limit", async () => {
  const { onAdd } = setup(compare.rows.map(row => row.scheme_id), true);
  expect(screen.getByTestId("ex-compare-add-full")).toHaveTextContent(copy.addFull);
  const input = screen.getByTestId("ex-compare-add-input");
  expect(input.matches(':disabled, [aria-disabled="true"]')).toBe(true);
  fireEvent.focus(input); fireEvent.change(input, { target: { value: "am" } });
  expect(screen.queryByRole("listbox")).toBeNull(); expect(api.searchFunds).not.toHaveBeenCalled(); expect(onAdd).not.toHaveBeenCalled();
});
it("uses the approved Enter add footer and clears the query", async () => {
  setup(); const input = await type(); await screen.findAllByRole("option");
  for (const text of [exploreCopy.moveHint, copy.addHint, exploreCopy.closeHint]) expect(screen.getByText(text)).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n === exploreCopy.clearSearch }));
  expect(input).toHaveValue(""); await waitFor(() => expect(screen.queryByRole("option")).toBeNull());
});
it("lets Tab leave the box without adding or navigating", async () => {
  const { onAdd } = setup(); const input = await type(); await screen.findAllByRole("option"); fireEvent.keyDown(input, { key: "Tab" }); expect(onAdd).not.toHaveBeenCalled();
});
