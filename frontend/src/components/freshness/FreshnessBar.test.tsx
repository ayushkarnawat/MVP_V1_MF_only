import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fxAllCurrent, fxPriyaOutdated, fxTwoOutdated } from "@/lib/freshness/fixtures";
import { barDismissed } from "@/lib/freshness/format";
import { FreshnessBar } from "./FreshnessBar";

beforeEach(() => { localStorage.clear(); vi.useFakeTimers(); vi.setSystemTime(new Date(fxPriyaOutdated.as_of)); });
afterEach(() => vi.useRealTimers());
function mount(rows = fxPriyaOutdated.rows) {
  const handlers = { onUpdate: vi.fn(), onOpenFamily: vi.fn() };
  const view = render(<FreshnessBar rows={rows} userId="sharma" {...handlers} />);
  return { ...handlers, ...view };
}
describe("FreshnessBar", () => {
  it("shows_one_outdated_member_with_neutral_copy_and_update", () => {
    const { onUpdate } = mount();
    expect(screen.getByTestId("mf-fr-bar")).toHaveTextContent("Priya's values may be outdated.");
    expect(screen.getByText("The last statement is up to 24 Oct 2026 (37 days).", { exact: true })).toBeInTheDocument();
    expect(screen.getByTestId("mf-fr-bar-link")).toHaveTextContent("Update Priya's data");
    fireEvent.click(screen.getByTestId("mf-fr-bar-link"));
    expect(onUpdate).toHaveBeenCalledWith("priya");
  });
  it("dismiss_hides_the_bar_for_the_account_week", () => {
    mount();
    const dismiss = screen.getByTestId("mf-fr-bar-dismiss");
    expect(dismiss).toHaveAccessibleName("Dismiss for a week");
    fireEvent.click(dismiss);
    expect(screen.queryByTestId("mf-fr-bar")).not.toBeInTheDocument();
    expect(barDismissed("sharma", Date.now())).toBe(true);
    expect(barDismissed("sharma", Date.now() + 7 * 86400000 + 1)).toBe(false);
  });
  it("renders_nothing_for_current_or_only_due_soon", () => {
    const current = mount(fxAllCurrent.rows);
    expect(screen.queryByTestId("mf-fr-bar")).not.toBeInTheDocument();
    current.unmount();
    mount([fxPriyaOutdated.rows[2]]);
    expect(screen.queryByTestId("mf-fr-bar")).not.toBeInTheDocument();
  });
  it("plural_copy_opens_family_members", () => {
    const { onOpenFamily } = mount(fxTwoOutdated.rows);
    expect(screen.getByTestId("mf-fr-bar")).toHaveTextContent("Values may be outdated for Priya and Asha.");
    expect(screen.getByTestId("mf-fr-bar-link")).toHaveTextContent("Open Family Members");
    fireEvent.click(screen.getByTestId("mf-fr-bar-link"));
    expect(onOpenFamily).toHaveBeenCalledOnce();
  });
});
