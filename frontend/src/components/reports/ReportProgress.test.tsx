import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import * as reportsApi from "../../lib/reports/reportsApi";
import { clearBackgroundReport, useBackgroundReport } from "./backgroundReports";
import { ReportJobFlow } from "./ReportJobFlow";
import { ReportProgress } from "./ReportProgress";

afterEach(() => {
  cleanup();
  clearBackgroundReport();
  vi.restoreAllMocks();
});

const chips = ["3 members", "21 pages", "46 lots sold", "1 lot with unknown date, listed separately", "Rules v2026.1"];
const jobPriya2of3 = { line: "Rahul's part done · Priya's part (2 of 3)…", percent: 50, partsDone: 1, partsTotal: 3, partName: "Priya" };
const saved = { fileName: "Capital-Gains-Tax_Sharma-family_FY2026-27.pdf", chips, vaultFull: false };
const props = () => ({ stage: "creating" as const, progress: jobPriya2of3, saved: null, onCancel: vi.fn(), onDownloadAgain: vi.fn(), onDone: vi.fn(), onTryAgain: vi.fn() });

it("RX5 announces member progress and does not cancel on Escape", () => {
  const callbacks = props(); render(<ReportProgress {...callbacks} />);
  expect(screen.getByTestId("mf-rp-progress")).toHaveAttribute("aria-live", "polite");
  expect(screen.getByTestId("mf-rp-progress-line")).toHaveTextContent("Rahul's part done · Priya's part (2 of 3)…");
  fireEvent.keyDown(screen.getByTestId("mf-rp-progress"), { key: "Escape" });
  expect(callbacks.onCancel).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(callbacks.onCancel).toHaveBeenCalledOnce();
});

it("RX6 shows the file and exact chips, links to created reports and permits another download", () => {
  const callbacks = props();
  render(<MemoryRouter><ReportProgress {...callbacks} stage="saved" saved={saved} /></MemoryRouter>);
  expect(screen.getByTestId("mf-rp-saved")).toHaveTextContent(saved.fileName);
  expect(screen.getAllByTestId("mf-rp-chip").map(chip => chip.textContent)).toEqual(chips);
  expect(screen.getByTestId("mf-rp-open-vault")).toHaveAttribute("href", "/portfolio/mutual-funds/vault?view=created");
  fireEvent.click(screen.getByTestId("mf-rp-download-again")); expect(callbacks.onDownloadAgain).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByTestId("mf-rp-done")); expect(callbacks.onDone).toHaveBeenCalledOnce();
});

it("a full Vault says the download succeeded and offers space management without claiming a saved copy", () => {
  render(<MemoryRouter><ReportProgress {...props()} stage="saved" saved={{ ...saved, vaultFull: true }} /></MemoryRouter>);
  expect(screen.getByText("Downloaded. Your Vault is full, so no copy was kept.")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Free up space" })).toBeInTheDocument();
  expect(screen.queryByText("Report saved to your Vault")).not.toBeInTheDocument();
});

it("uses the approved failure message and a working Try again button", () => {
  const callbacks = props(); render(<ReportProgress {...callbacks} stage="failed" />);
  expect(screen.getByText("We couldn't make this report. Try again.")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(callbacks.onTryAgain).toHaveBeenCalledOnce();
});

function BgProbe() {
  const entry = useBackgroundReport();
  return <output data-testid="bg-probe">{entry ? `${entry.job.job_id}:${entry.stage}` : "none"}</output>;
}

it("run_in_background_closes_dialog_and_keeps_job", async () => {
  const cancelSpy = vi.spyOn(reportsApi, "cancelReportJob").mockResolvedValue(undefined);
  vi.spyOn(reportsApi, "getReportJob").mockResolvedValue({
    job_id: "job-bg-1",
    status: "preparing",
    kind: "tax",
    parts_done: 1,
    parts_total: 2,
    part_name: "Priya",
  });
  const onClose = vi.fn();
  render(
    <>
      <BgProbe />
      <ReportJobFlow
        job={{ job_id: "job-bg-1", status: "preparing", kind: "tax", parts_done: 1, parts_total: 2, part_name: "Priya" }}
        onClose={onClose}
        onChoose={vi.fn()}
      />
    </>,
  );
  fireEvent.click(await screen.findByTestId("mf-rp-run-in-background"));
  expect(onClose).toHaveBeenCalledOnce();
  expect(cancelSpy).not.toHaveBeenCalled();
  expect(screen.getByTestId("bg-probe")).toHaveTextContent("job-bg-1:creating");
});

it("cancel_still_cancels", async () => {
  const cancelSpy = vi.spyOn(reportsApi, "cancelReportJob").mockResolvedValue(undefined);
  const onClose = vi.fn();
  render(
    <>
      <BgProbe />
      <ReportJobFlow
        job={{ job_id: "job-cancel-1", status: "preparing", kind: "tax", parts_done: 0, parts_total: 2, part_name: "Rahul" }}
        onClose={onClose}
        onChoose={vi.fn()}
      />
    </>,
  );
  fireEvent.click(await screen.findByRole("button", { name: "Cancel" }));
  expect(onClose).toHaveBeenCalledOnce();
  expect(cancelSpy).toHaveBeenCalledWith("job-cancel-1");
  expect(screen.getByTestId("bg-probe")).toHaveTextContent("none");
});
