import { fireEvent, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { useLocation } from "react-router";
import { renderInShell } from "@/shell/testing";
import { COMPARE_TRAY_STORAGE_KEY, resetCompareTrayForTests } from "../useCompareTray";
import { exploreCompareCopy as copy } from "../exploreCopy";
import golden from "../fixtures/compare.json";
import { CompareToggle } from "./CompareToggle";

const fund = golden.rows[0]; const ids = golden.rows.map(row => row.scheme_id);
let currentLocation = "";
function LocationProbe() { const { pathname, search } = useLocation(); currentLocation = pathname + search; return <output data-testid="probe">{pathname + search}</output>; }
function setup(selected: string[]) {
  sessionStorage.setItem(COMPARE_TRAY_STORAGE_KEY, JSON.stringify(selected)); resetCompareTrayForTests({ rereadStorage: true });
  return renderInShell(<><CompareToggle schemeId={fund.scheme_id} fundName={fund.name} /><LocationProbe /></>, { path: "/explore/screener" });
}
afterEach(() => { expect(currentLocation).toBe("/explore/screener"); resetCompareTrayForTests(); });
it("adds an unselected fund with its name in the accessible label", () => {
  setup([]); const button = screen.getByRole("button", { name: (n: string) => n === `${copy.toggleAdd}, ${fund.name}` });
  expect(button).toHaveTextContent(copy.toggleAdd); fireEvent.click(button);
  expect(JSON.parse(sessionStorage.getItem(COMPARE_TRAY_STORAGE_KEY)!)).toEqual([fund.scheme_id]);
  expect(screen.getByTestId("ex-compare-toggle")).toHaveAttribute("aria-pressed", "true");
});
it("removes a selected fund even from a full tray", () => {
  setup(ids); const button = screen.getByRole("button", { name: (n: string) => n === `${copy.toggleIn}, ${fund.name}` });
  expect(button).toHaveAttribute("aria-pressed", "true"); fireEvent.click(button);
  expect(JSON.parse(sessionStorage.getItem(COMPARE_TRAY_STORAGE_KEY)!)).toEqual(ids.slice(1));
  expect(screen.getByTestId("ex-compare-toggle")).toHaveTextContent(copy.toggleAdd);
});
it("disables an unselected fund when three other ids fill the tray", () => {
  const selected = [ids[1], ids[2], "00000000-0000-0000-0000-000000000004"]; setup(selected);
  const button = screen.getByRole("button", { name: (n: string) => n === `${copy.toggleFull}, ${fund.name}` });
  expect(button).toHaveAttribute("aria-disabled", "true"); fireEvent.click(button);
  expect(JSON.parse(sessionStorage.getItem(COMPARE_TRAY_STORAGE_KEY)!)).toEqual(selected);
});
