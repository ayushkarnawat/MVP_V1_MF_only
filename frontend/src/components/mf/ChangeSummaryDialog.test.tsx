import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { fxChangeSummary } from "@/lib/freshness/fixtures";
import type { ChangeSummary } from "@/lib/freshness/types";
import { ChangeSummaryDialog } from "./ChangeSummaryDialog";

function Location() { return <output aria-label="Route path">{useLocation().pathname}</output>; }
function mount(summaries: ChangeSummary[] = [fxChangeSummary]) {
  const onDone = vi.fn();
  const view = render(<MemoryRouter><ChangeSummaryDialog summaries={summaries} onDone={onDone} /><Location /></MemoryRouter>);
  return { onDone, ...view };
}
describe("ChangeSummaryDialog", () => {
  it("shows_the_statement_changes_and_missing_folio_link", () => {
    mount();
    const dialog = screen.getByRole("dialog", { name: "Asha's statement is in" });
    expect(dialog).toBe(screen.getByTestId("mf-fr-cs-dialog"));
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toHaveFocus();
    expect(screen.getByText("Up to 31 Oct 2026 · replaces the one up to 30 Sep 2026", { exact: true })).toBeInTheDocument();
    expect(screen.getByText("Since the last statement", { exact: true })).toBeInTheDocument();
    for (const [id, label, value] of [
      ["new-transactions", "New transactions", "2"],
      ["value-change", "Value change", "+₹18,240"],
    ]) {
      const row = within(screen.getByTestId(`mf-fr-cs-row-${id}`));
      expect(row.getByText(label, { exact: true })).toBeInTheDocument();
      expect(row.getByText(value, { exact: true })).toBeInTheDocument();
    }
    const newFundRow = within(screen.getByTestId("mf-fr-cs-row-new-fund"));
    expect(newFundRow.getByText("New funds (1)", { exact: true })).toBeInTheDocument();
    expect(newFundRow.getByRole("list", { name: "New funds (1)" })).toBeInTheDocument();
    expect(newFundRow.getAllByTestId("mf-fr-cs-new-fund-item")).toHaveLength(1);
    expect(newFundRow.getByText("Delta Short Duration", { exact: true })).toBeInTheDocument();
    expect(screen.getByText("+₹18,240")).toHaveClass("text-[var(--pos-text)]");
    expect(screen.getByTestId("mf-fr-cs-missing")).toHaveTextContent("Folio ••••4471 (Beacon Liquid) is missing from this statement. It may be registered with a different email or mobile.");
    const link = screen.getByTestId("mf-fr-cs-link");
    expect(link).toHaveTextContent("Check folio health");
    fireEvent.click(link);
    expect(screen.getByLabelText("Route path")).toHaveTextContent("/profile/folio-health");
  });
  it("omits_rows_and_warning_when_the_summary_has_none", () => {
    mount([{ ...fxChangeSummary, new_funds: [], value_change: null, missing_folios: [] }]);
    expect(screen.queryByTestId("mf-fr-cs-row-new-fund")).not.toBeInTheDocument();
    expect(screen.queryByText(/New funds/)).not.toBeInTheDocument();
    expect(screen.queryByText("Value change", { exact: true })).not.toBeInTheDocument();
    expect(screen.queryByTestId("mf-fr-cs-missing")).not.toBeInTheDocument();
  });
  it("renders_12_new_funds_in_a_focusable_scroll_list_with_hint_and_note", () => {
    const funds = Array.from({ length: 12 }, (_, i) => `Sample Mutual Fund ${i + 1} - Direct Plan - Growth`);
    mount([{ ...fxChangeSummary, new_funds: funds }]);
    const block = within(screen.getByTestId("mf-fr-cs-row-new-fund"));
    expect(block.getByText("New funds (12)", { exact: true })).toBeInTheDocument();
    expect(block.getByText("scroll for more", { exact: true })).toBeInTheDocument();
    expect(block.getByText("Names as in your statement. Amounts and units are in Portfolio.", { exact: true })).toBeInTheDocument();
    const list = block.getByRole("list", { name: "New funds (12)" });
    expect(list).toHaveAttribute("tabindex", "0");
    const items = block.getAllByRole("listitem");
    expect(items).toHaveLength(12);
    expect(items.map((el) => el.textContent)).toEqual(funds);
  });
  it("renders_3_new_funds_without_scroll_hint_and_not_focusable", () => {
    const funds = ["Fund One", "Fund Two", "Fund Three"];
    mount([{ ...fxChangeSummary, new_funds: funds }]);
    const block = within(screen.getByTestId("mf-fr-cs-row-new-fund"));
    expect(block.getByText("New funds (3)", { exact: true })).toBeInTheDocument();
    expect(block.queryByText("scroll for more", { exact: true })).not.toBeInTheDocument();
    const list = block.getByRole("list", { name: "New funds (3)" });
    expect(list).not.toHaveAttribute("tabindex");
    expect(block.getAllByRole("listitem")).toHaveLength(3);
  });
  it("renders_a_very_long_fund_name_without_truncation", () => {
    const longName = "Very Long AMC Name Ultra Mega Multi Asset Allocation Opportunities Fund - Direct Plan - Growth Option (Formerly Known As Something Even Longer)";
    mount([{ ...fxChangeSummary, new_funds: [longName] }]);
    const item = screen.getByTestId("mf-fr-cs-new-fund-item");
    expect(item).toHaveTextContent(longName);
    expect(item).not.toHaveAttribute("title");
    expect(item.querySelector(".truncate")).toBeNull();
  });
  it("done_advances_one_person_at_a_time_then_finishes", () => {
    const { onDone } = mount([fxChangeSummary, { ...fxChangeSummary, member_id: "rahul", member_name: "Rahul" }]);
    expect(screen.getAllByRole("dialog")).toHaveLength(1);
    fireEvent.click(screen.getByTestId("mf-fr-cs-done"));
    expect(screen.getByRole("dialog", { name: "Rahul's statement is in" })).toBeInTheDocument();
    expect(onDone).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Done" }));
    expect(onDone).toHaveBeenCalledOnce();
  });
  it("escape_equals_done", () => {
    const { onDone } = mount();
    fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });
    expect(onDone).toHaveBeenCalledOnce();
  });
  it("zero_new_transactions_shows_the_current_data_sentence", () => {
    mount([{ ...fxChangeSummary, new_transactions: 0, new_funds: [], value_change: null, missing_folios: [] }]);
    expect(screen.getByText("Nothing new: your data is up to date to 31 Oct 2026", { exact: true })).toBeInTheDocument();
  });
  it.each([
    ["CAS-only", [fxChangeSummary], "Asha's statement is in"],
    ["MF Central-only", [{ ...fxChangeSummary, member_id: "rahul", member_name: "Rahul", new_funds: [], missing_folios: [] }], "Rahul's statement is in"],
    ["mixed", [fxChangeSummary, { ...fxChangeSummary, member_id: "priya", member_name: "Priya" }], "Asha's statement is in"],
  ] satisfies [string, ChangeSummary[], string][])("accepts_source_neutral_results_for_%s_imports", (_source, summaries, title) => {
    mount([...summaries]);
    expect(screen.getByRole("dialog", { name: title })).toBeInTheDocument();
    expect(screen.getAllByRole("dialog")).toHaveLength(1);
  });
});
