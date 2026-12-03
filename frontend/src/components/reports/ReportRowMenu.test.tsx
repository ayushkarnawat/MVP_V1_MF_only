import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { createReportAgain } from "../../lib/reports/reportsApi";
import { ReportRowMenu } from "./ReportRowMenu";

vi.mock("../../lib/reports/reportsApi", () => ({ createReportAgain: vi.fn().mockResolvedValue({ job_id: "new-report-job", status: "preparing" }) }));

it("RX7 creates again from the saved report id and keeps the other row actions available", async () => {
  const callbacks = { onDownload: vi.fn(), onRename: vi.fn(), onDelete: vi.fn(), onCreated: vi.fn() };
  render(<ReportRowMenu documentId="saved-tax-report" {...callbacks} />);
  fireEvent.click(screen.getByTestId("mf-rp-row-menu"));
  for (const label of ["Download", "Rename", "Delete", "Create again with today's data"]) {
    expect(screen.getByRole("menuitem", { name: label })).toBeInTheDocument();
  }
  fireEvent.click(screen.getByRole("menuitem", { name: "Create again with today's data" }));
  await waitFor(() => expect(createReportAgain).toHaveBeenCalledExactlyOnceWith("saved-tax-report"));
  expect(callbacks.onDelete).not.toHaveBeenCalled();
});
