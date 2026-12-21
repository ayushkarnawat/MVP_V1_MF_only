import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fxBothSources, fxFlagOff, fxMfcFetchedToday, fxMfcPausedAndDown, fxNoStatement, fxPriyaOutdated } from "@/lib/freshness/fixtures";
import { FR } from "@/lib/freshness/freshnessCopy";
import { FamilyDataPopover } from "./FamilyDataPopover";

beforeEach(() => { vi.useFakeTimers(); vi.setSystemTime(new Date(fxMfcFetchedToday.as_of)); });
afterEach(() => vi.useRealTimers());
function mount(data = fxPriyaOutdated) {
  const handlers = { onUpload: vi.fn(), onFetch: vi.fn(), onManage: vi.fn() };
  render(<FamilyDataPopover rows={data.rows} mfcLive={data.mfc_live} {...handlers} />);
  return handlers;
}
describe("FamilyDataPopover", () => {
  it("shows_each_date_source_status_and_only_due_update_actions", () => {
    const { onManage } = mount();
    const popover = screen.getByRole("dialog", { name: "Family data" });
    expect(popover).toBe(screen.getByTestId("mf-fr-popover"));
    expect(within(popover).getByText("How current each person's numbers are", { exact: true })).toBeInTheDocument();
    for (const [id, subtitle, status] of [
      ["rahul", "MF Central · fetched 28 Nov · 2 days", "Up to date"],
      ["priya", "CAS · statement up to 24 Oct · 37 days", "Outdated"],
      ["asha", "CAS · statement up to 31 Oct · 30 days", "Due soon"],
    ]) {
      expect(within(screen.getByTestId(`mf-fr-row-${id}`)).getByText(subtitle, { exact: true })).toBeInTheDocument();
      expect(screen.getByTestId(`mf-fr-status-${id}`)).toHaveTextContent(status);
    }
    expect(screen.getAllByText("CAS · detailed", { exact: true })).toHaveLength(2);
    expect(screen.getByText("MF Central", { exact: true })).toBeInTheDocument();
    expect(screen.queryByTestId("mf-fr-update-rahul")).not.toBeInTheDocument();
    expect(screen.getByTestId("mf-fr-update-priya")).toHaveAccessibleName("Update");
    expect(screen.getByTestId("mf-fr-update-asha")).toHaveAccessibleName("Update");
    expect(screen.getByTestId("mf-fr-footnote")).toHaveTextContent(FR.footnoteDefault);
    fireEvent.click(screen.getByRole("button", { name: "Manage" }));
    expect(onManage).toHaveBeenCalledOnce();
  });
  it("shows_fetched_today_time_and_next_fetch", () => {
    mount(fxMfcFetchedToday);
    expect(screen.getByText("MF Central · fetched today 10:42", { exact: true })).toBeInTheDocument();
    expect(screen.getByText("CAS · statement up to 30 Nov · today", { exact: true })).toBeInTheDocument();
    expect(screen.getByTestId("mf-fr-note-rahul")).toHaveTextContent("Next fetch tomorrow");
    expect(screen.getByTestId("mf-fr-footnote")).toHaveTextContent(FR.footnoteMfc);
  });
  it("shows_down_and_wait_notes_with_the_cas_fallback", () => {
    mount(fxMfcPausedAndDown);
    expect(screen.getByTestId("mf-fr-note-rahul")).toHaveTextContent("MF Central isn't responding right now.");
    expect(screen.getByTestId("mf-fr-update-rahul")).toBeInTheDocument();
    expect(screen.getByTestId("mf-fr-note-priya")).toHaveTextContent("Next fetch from 3 Dec");
    expect(screen.getByTestId("mf-fr-footnote")).toHaveTextContent(FR.footnoteDown);
    expect(screen.getByText("Why is there a limit?", { exact: true })).toBeInTheDocument();
  });
  it("shows_both_sources_and_marks_only_the_newest_as_used", () => {
    mount(fxBothSources);
    const rahul = within(screen.getByTestId("mf-fr-row-rahul"));
    expect(rahul.getByText("Newest: MF Central · 28 Nov · 2 days", { exact: true })).toBeInTheDocument();
    expect(rahul.getByText("CAS · detailed", { exact: true })).toBeInTheDocument();
    expect(rahul.getByText("MF Central", { exact: true })).toBeInTheDocument();
    expect(rahul.getAllByText("← used", { exact: true })).toHaveLength(1);
    expect(rahul.getByText("← used").parentElement).toHaveTextContent("fetched 28 Nov");
    expect(screen.getByTestId("mf-fr-footnote")).toHaveTextContent(FR.footnoteBoth);
  });
  it("keeps_the_no_data_import_action", () => {
    const { onUpload } = mount(fxNoStatement);
    expect(screen.getByText("No data yet", { exact: true })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Import statement" }));
    expect(onUpload).toHaveBeenCalledWith(fxNoStatement.rows[0].member_id);
  });
  it("flag_off_hides_every_mf_central_string_including_notes", () => {
    const { onUpload } = mount(fxFlagOff);
    expect(screen.getByTestId("mf-fr-popover").textContent).not.toContain("MF Central");
    fireEvent.click(screen.getByTestId("mf-fr-update-priya"));
    expect(onUpload).toHaveBeenCalledWith("priya");
    expect(screen.queryByTestId("mf-fr-menu")).not.toBeInTheDocument();
  });
});
