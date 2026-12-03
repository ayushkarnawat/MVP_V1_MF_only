import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { fxAshaFiftySeven, fxNoStatement } from "@/lib/freshness/fixtures";
import { LastStatementCell } from "./LastStatementCell";

describe("LastStatementCell", () => {
  it("shows_due_soon_and_outdated_dates_with_update_buttons", () => {
    const onUpdate = vi.fn();
    const view = render(<LastStatementCell row={fxAshaFiftySeven.rows[1]} onUpdate={onUpdate} />);
    expect(screen.getByTestId("mf-fr-last-statement-priya")).toHaveTextContent("24 Oct 2026");
    expect(screen.getByText("· Due soon", { exact: true })).toBeInTheDocument();
    const update = screen.getByTestId("mf-fr-update-priya");
    expect(update).toHaveAccessibleName("Update");
    fireEvent.click(update);
    expect(onUpdate).toHaveBeenCalledWith("priya");
    view.rerender(<LastStatementCell row={fxAshaFiftySeven.rows[2]} onUpdate={onUpdate} />);
    expect(screen.getByTestId("mf-fr-last-statement-asha")).toHaveTextContent("30 Sep 2026");
    expect(screen.getByText("· 57 days old", { exact: true })).toBeInTheDocument();
  });
  it("keeps_add_statement_for_current_members_and_handles_no_statement", () => {
    const onUpdate = vi.fn();
    const view = render(<LastStatementCell row={fxAshaFiftySeven.rows[0]} onUpdate={onUpdate} />);
    expect(screen.getByTestId("mf-fr-update-rahul")).toHaveAccessibleName("Add statement");
    view.rerender(<LastStatementCell row={fxNoStatement.rows[0]} onUpdate={onUpdate} />);
    expect(screen.getByText("No statement yet", { exact: true })).toBeInTheDocument();
  });
});
