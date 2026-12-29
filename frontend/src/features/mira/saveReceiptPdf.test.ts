import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { downloadReportFile, getReportJob } from "../../lib/reports/reportsApi";
import { saveReceiptPdf } from "./miraApi";

vi.mock("../../lib/reports/reportsApi", () => ({ getReportJob: vi.fn(), downloadReportFile: vi.fn() }));

describe("saveReceiptPdf", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({ job_id: "job-1" }), { status: 202 })));
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
    vi.clearAllMocks();
  });

  it("waits until the report is ready, then gives the file", async () => {
    const blob = new Blob(["pdf"]);
    vi.mocked(getReportJob)
      .mockResolvedValueOnce({ job_id: "job-1", status: "preparing" })
      .mockResolvedValueOnce({ job_id: "job-1", status: "ready" });
    vi.mocked(downloadReportFile).mockResolvedValue({ blob, fileName: "x.pdf" });
    const file = saveReceiptPdf("r1");
    await vi.advanceTimersByTimeAsync(2000);
    await expect(file).resolves.toBe(blob);
    expect(getReportJob).toHaveBeenCalledTimes(2);
  });

  it("a failed report is an error, not an endless wait", async () => {
    vi.mocked(getReportJob).mockResolvedValue({ job_id: "job-1", status: "failed" });
    await expect(saveReceiptPdf("r1")).rejects.toThrow();
    expect(downloadReportFile).not.toHaveBeenCalled();
  });
});
