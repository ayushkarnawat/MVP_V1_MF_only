import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { ApiError } from "../../lib/apiClient";
import { createReport } from "../../lib/reports/reportsApi";
import { CreateTaxReportDialog } from "./CreateTaxReportDialog";

vi.mock("../../lib/reports/reportsApi", () => ({ createReport: vi.fn() }));
const members = [{ id: "rahul", name: "Rahul" }, { id: "priya", name: "Priya" }, { id: "asha", name: "Asha" }];
const props = () => ({ open: true, members, availableYears: ["2026-27"], taxYear: "2026-27", scope: "family", ruleVersion: "v2026.1", onClose: vi.fn(), onCreated: vi.fn() });
beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(createReport).mockResolvedValue({ job_id: "tax-job", status: "preparing" });
});

it("RX4 creates the family report with all five optional sections and mandatory rules", async () => {
  render(<CreateTaxReportDialog {...props()} />);
  expect(screen.getByTestId("mf-rp-dialog")).toHaveAttribute("role", "dialog");
  expect(screen.getByTestId("mf-rp-section-rules")).toHaveAttribute("aria-disabled", "true");
  expect(screen.getByTestId("mf-rp-folios")).not.toBeChecked();
  expect(screen.getByTestId("mf-rp-unknown-apart")).toBeChecked();
  fireEvent.click(screen.getByTestId("mf-rp-create"));
  await waitFor(() => expect(createReport).toHaveBeenCalledExactlyOnceWith("tax", {
    tax_year: "2026-27", for: "family", sections: ["summary", "realised", "unrealised", "idcw", "schedule"], show_folios: false, unknown_apart: true,
  }));
});

it("RX4 keeps the rule table included when optional sections and folio visibility change", async () => {
  render(<CreateTaxReportDialog {...props()} />);
  fireEvent.click(screen.getByTestId("mf-rp-section-unrealised"));
  fireEvent.click(screen.getByTestId("mf-rp-section-rules"));
  expect(screen.getByTestId("mf-rp-section-rules")).toHaveAttribute("aria-disabled", "true");
  fireEvent.click(screen.getByTestId("mf-rp-folios"));
  fireEvent.click(screen.getByTestId("mf-rp-create"));
  await waitFor(() => expect(createReport).toHaveBeenCalledWith("tax", {
    tax_year: "2026-27", for: "family", sections: ["summary", "realised", "idcw", "schedule"], show_folios: true, unknown_apart: true,
  }));
});

it("Escape closes the chooser and restores focus to its opener", () => {
  const onClose = vi.fn();
  const opener = document.createElement("button"); document.body.append(opener); opener.focus();
  const { unmount } = render(<CreateTaxReportDialog {...props()} onClose={onClose} />);
  fireEvent.keyDown(screen.getByTestId("mf-rp-dialog"), { key: "Escape" });
  expect(onClose).toHaveBeenCalledOnce();
  unmount(); expect(opener).toHaveFocus(); opener.remove();
});

it("report_dialog_shows_message_on_409_and_429", async () => {
  vi.mocked(createReport).mockRejectedValueOnce(new ApiError(409, "conflict"));
  render(<CreateTaxReportDialog {...props()} />);
  fireEvent.click(screen.getByTestId("mf-rp-create"));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "A report is already being created. Please wait for it to finish.",
  );

  vi.mocked(createReport).mockRejectedValueOnce(new ApiError(429, "rate_limit"));
  fireEvent.click(screen.getByTestId("mf-rp-create"));
  await waitFor(() =>
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Too many report requests. Please wait a moment and try again.",
    ),
  );
});
