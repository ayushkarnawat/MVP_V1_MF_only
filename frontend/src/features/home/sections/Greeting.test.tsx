import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { fixture } from "../fixtures";
import type { SummaryResponse } from "../types";
import { Greeting } from "./Greeting";
import { fxAllCurrent, fxNoStatement, fxPriyaOutdated } from "@/lib/freshness/fixtures";
import type { FreshnessResponse } from "@/lib/freshness/types";

const family = () => fixture<SummaryResponse>("summary_family");

describe("Greeting: states", () => {
  it("shows a loading placeholder with an accessible name and no heading", () => {
    render(<Greeting status="loading" summary={null} onImport={() => {}} />);
    expect(screen.getByRole("status", { name: "Loading greeting" })).toBeInTheDocument();
    expect(screen.queryByRole("heading")).toBeNull();
  });

  it("shows only a neutral heading when the summary could not be loaded", () => {
    render(<Greeting status="error" summary={null} onImport={() => {}} />);
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Welcome back");
    expect(screen.queryByTestId("greeting-sentence")).toBeNull();
    expect(screen.queryByTestId("members-chip")).toBeNull();
  });

  it("treats data status without a summary like an error", () => {
    render(<Greeting status="data" summary={null} onImport={() => {}} />);
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Welcome back");
  });

  it("asks for an import when there are no holdings, still greeting by name", () => {
    const onImport = vi.fn();
    render(<Greeting status="data" summary={fixture<SummaryResponse>("summary_empty")} onImport={onImport} />);
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Good evening, Asha");
    expect(screen.getByText("Import a statement to see your portfolio.")).toBeInTheDocument();
    expect(screen.queryByTestId("greeting-sentence")).toBeNull();
    expect(screen.queryByTestId("members-chip")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Import statement" }));
    expect(onImport).toHaveBeenCalledTimes(1);
    expect(onImport.mock.calls[0][0]).toBeUndefined();
  });
});

describe("Greeting: normal state", () => {
  it("greets by name with the server's greeting word", () => {
    render(<Greeting status="data" summary={family()} onImport={() => {}} />);
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Good evening, Asha");
  });

  it.each([["morning"], ["afternoon"], ["evening"]] as const)("uses the %s word", greeting => {
    render(<Greeting status="data" summary={{ ...family(), greeting }} onImport={() => {}} />);
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe(`Good ${greeting}, Asha`);
  });

  it("greets without a comma when there is no name", () => {
    render(<Greeting status="data" summary={{ ...family(), display_name: "" }} onImport={() => {}} />);
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Good evening");
  });

  it("shows a sun by day and a moon in the evening", () => {
    const day = render(<Greeting status="data" summary={{ ...family(), greeting: "afternoon" }} onImport={() => {}} />);
    expect(screen.getByTestId("greeting-icon").getAttribute("data-icon")).toBe("sun");
    day.unmount();
    render(<Greeting status="data" summary={family()} onImport={() => {}} />);
    expect(screen.getByTestId("greeting-icon").getAttribute("data-icon")).toBe("moon");
  });

  it("writes the status sentence from the summary", () => {
    render(<Greeting status="data" summary={family()} onImport={() => {}} />);
    expect(screen.getByTestId("greeting-sentence").textContent).toBe(
      "Your family portfolio is up ₹12 (0.23%) today. Asha Large Cap drove most of the gains.",
    );
  });

  it("shows the data line as a chip in a family with several members, and nothing in a member's view", () => {
    const { unmount } = render(<Greeting status="data" summary={family()} onImport={() => {}} />);
    expect(screen.getByTestId("members-chip").textContent).toContain("Data from 2 of 2 family members");
    unmount();
    render(<Greeting status="data" summary={fixture<SummaryResponse>("summary_member")} onImport={() => {}} />);
    expect(screen.queryByTestId("members-chip")).toBeNull();
  });
});

function renderFreshGreeting(data: FreshnessResponse, displayName = "Asha") {
  const onImport = vi.fn();
  const summary = { ...family(), display_name: displayName,
    data_line: `Data from ${data.rows.filter(row => row.status !== "no_statements").length} of ${data.rows.length} family members`,
    members: data.rows.map(row => ({ id: row.member_id, name: row.name, has_data: row.status !== "no_statements" })),
  };
  const additions = { freshnessRows: data.rows, mfcLive: data.mfc_live };
  render(<Greeting status="data" summary={summary} onImport={onImport} {...additions} />);
  return onImport;
}

describe("Greeting: Family data", () => {
  it("keeps_the_current_chip_text_and_classes", () => {
    renderFreshGreeting(fxAllCurrent);
    const chip = screen.getByTestId("members-chip");
    expect(chip).toHaveTextContent("Data from 3 of 3 family members");
    expect(chip).toHaveClass("rounded-full", "border-[var(--ui-border)]", "bg-[var(--ui-elevated)]", "text-[var(--ui-text)]");
    expect(chip).not.toHaveAttribute("data-tone", "warn");
  });
  it("warns_and_names_the_outdated_member", () => {
    renderFreshGreeting(fxPriyaOutdated);
    expect(screen.getByTestId("members-chip")).toHaveTextContent("Priya's data is 37 days old");
    expect(screen.getByTestId("members-chip")).toHaveAttribute("data-tone", "warn");
  });
  it("toggles_the_family_data_dialog", () => {
    renderFreshGreeting(fxPriyaOutdated);
    const chip = screen.getByTestId("members-chip");
    expect(chip).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(chip);
    expect(screen.getByRole("dialog", { name: "Family data" })).toBeInTheDocument();
    expect(chip).toHaveAttribute("aria-expanded", "true");
    fireEvent.click(chip);
    expect(screen.queryByRole("dialog", { name: "Family data" })).not.toBeInTheDocument();
  });
  it("focuses_the_popup_and_escape_returns_focus_to_the_chip", () => {
    renderFreshGreeting(fxPriyaOutdated);
    const chip = screen.getByTestId("members-chip");
    fireEvent.click(chip);
    const dialog = screen.getByRole("dialog", { name: "Family data" });
    expect(dialog).toHaveFocus();
    fireEvent.keyDown(dialog, { key: "Escape" });
    expect(screen.queryByRole("dialog", { name: "Family data" })).not.toBeInTheDocument();
    expect(chip).toHaveFocus();
  });
  it("closes_outside_but_not_inside_the_popup", () => {
    renderFreshGreeting(fxPriyaOutdated);
    fireEvent.click(screen.getByTestId("members-chip"));
    fireEvent.mouseDown(screen.getByRole("dialog", { name: "Family data" }));
    expect(screen.getByRole("dialog", { name: "Family data" })).toBeInTheDocument();
    fireEvent.mouseDown(document.body);
    expect(screen.queryByRole("dialog", { name: "Family data" })).not.toBeInTheDocument();
  });
  it("replaces_Data_imported_with_exact_source_and_age_rows", () => {
    renderFreshGreeting(fxPriyaOutdated);
    fireEvent.click(screen.getByTestId("members-chip"));
    const dialog = within(screen.getByRole("dialog", { name: "Family data" }));
    expect(dialog.getByText("CAS · statement up to 24 Oct · 37 days", { exact: true })).toBeInTheDocument();
    expect(dialog.getByText("MF Central · fetched 28 Nov · 2 days", { exact: true })).toBeInTheDocument();
    expect(dialog.queryByText("Data imported", { exact: true })).not.toBeInTheDocument();
  });
  it("the_account_holder_without_data_still_has_a_targeted_import_action", () => {
    const data = { ...fxAllCurrent, rows: [fxNoStatement.rows[0], fxAllCurrent.rows[0]] };
    const onImport = renderFreshGreeting(data);
    expect(screen.getByRole("heading", { name: /Asha/ })).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("members-chip"));
    const asha = within(screen.getByTestId("mf-fr-row-asha"));
    expect(asha.getByText("No data yet", { exact: true })).toBeInTheDocument();
    fireEvent.click(asha.getByRole("button", { name: "Import statement" }));
    expect(onImport).toHaveBeenCalledWith("asha");
  });
});
