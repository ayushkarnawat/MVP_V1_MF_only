import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ReportJobFlow } from "./ReportJobFlow";

vi.mock("../../lib/reports/useReportJob", () => ({ useReportJob: () => ({
  stage: "failed", progress: { line: "", percent: 0, partsDone: 0, partsTotal: 0, partName: null },
  saved: null, follow: vi.fn(), cancel: vi.fn(), downloadAgain: vi.fn(),
}) }));

it("returns to the report chooser when retrying a failed job", () => {
  const onClose = vi.fn(), onChoose = vi.fn();
  render(<ReportJobFlow job={{ job_id: "failed", status: "failed" }} onClose={onClose} onChoose={onChoose} />);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(onClose).toHaveBeenCalledOnce();
  expect(onChoose).toHaveBeenCalledOnce();
});
