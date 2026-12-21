import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import * as api from "./reportsApi";
import { useReportJob } from "./useReportJob";

vi.mock("./reportsApi", () => ({ createReport: vi.fn(), getReportJob: vi.fn(), downloadReportFile: vi.fn(), cancelReportJob: vi.fn() }));
const params = { tax_year: "2026-27", for: "family" };
const preparing = { job_id: "tax-job", status: "preparing" as const, parts_done: 1, parts_total: 3, part_name: "Priya" };
const ready = { ...preparing, status: "ready" as const, parts_done: 3, pages: 21, vault_full: false, saved_document_id: "saved-tax-report", file_name: "Capital-Gains-Tax_Sharma-family_FY2026-27.pdf", chips: ["3 members", "21 pages", "46 lots sold", "1 lot with unknown date, listed separately", "Rules v2026.1"] };

it("follows a drawer-created job without creating a duplicate report", async () => {
  const { result } = renderHook(() => useReportJob());
  await act(async () => { await result.current.follow(ready); });
  expect(api.createReport).not.toHaveBeenCalled();
  expect(api.downloadReportFile).toHaveBeenCalledExactlyOnceWith(ready.job_id);
  expect(result.current.stage).toBe("saved");
});

beforeEach(() => {
  vi.useFakeTimers(); vi.clearAllMocks();
  vi.mocked(api.createReport).mockResolvedValue(preparing);
  vi.mocked(api.getReportJob).mockResolvedValue(preparing);
  vi.mocked(api.downloadReportFile).mockResolvedValue({ blob: new Blob(["synthetic PDF"], { type: "application/pdf" }), fileName: ready.file_name });
  vi.mocked(api.cancelReportJob).mockResolvedValue(undefined);
  vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:synthetic-report");
  vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
});
afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); });

it.each([false, true])("polls at one second and downloads once on ready, vault_full=%s", async vaultFull => {
  const { result, unmount } = renderHook(() => useReportJob());
  expect(result.current.stage).toBe("choose");
  await act(async () => { await result.current.start("tax", params); });
  expect(result.current.stage).toBe("creating");
  const polls = vi.mocked(api.getReportJob).mock.calls.length;
  await act(async () => { await vi.advanceTimersByTimeAsync(999); });
  expect(api.getReportJob).toHaveBeenCalledTimes(polls);
  vi.mocked(api.getReportJob).mockResolvedValue({ ...ready, vault_full: vaultFull, saved_document_id: vaultFull ? null : "saved-tax-report" });
  await act(async () => { await vi.advanceTimersByTimeAsync(1); });
  expect(api.getReportJob).toHaveBeenCalledTimes(polls + 1);
  expect(api.downloadReportFile).toHaveBeenCalledExactlyOnceWith("tax-job");
  expect(HTMLAnchorElement.prototype.click).toHaveBeenCalledOnce();
  expect(result.current.stage).toBe("saved");
  expect(result.current.saved).toMatchObject({ fileName: ready.file_name, chips: ready.chips, vaultFull });
  await act(async () => { await vi.advanceTimersByTimeAsync(5000); });
  expect(api.downloadReportFile).toHaveBeenCalledOnce();
  expect(HTMLAnchorElement.prototype.click).toHaveBeenCalledOnce();
  await act(async () => { await result.current.downloadAgain(); });
  expect(HTMLAnchorElement.prototype.click).toHaveBeenCalledTimes(2);
  unmount();
});

it("cancel stops polling and prevents a late ready response from downloading", async () => {
  const { result, unmount } = renderHook(() => useReportJob());
  await act(async () => { await result.current.start("tax", params); });
  let finishPoll!: (job: typeof ready) => void;
  vi.mocked(api.getReportJob).mockImplementationOnce(() => new Promise<typeof ready>(resolve => { finishPoll = resolve; }));
  await act(async () => { await vi.advanceTimersByTimeAsync(1000); });
  await act(async () => { await result.current.cancel(); });
  expect(api.cancelReportJob).toHaveBeenCalledExactlyOnceWith("tax-job");
  await act(async () => { finishPoll(ready); });
  const polls = vi.mocked(api.getReportJob).mock.calls.length;
  await act(async () => { await vi.advanceTimersByTimeAsync(5000); });
  expect(api.getReportJob).toHaveBeenCalledTimes(polls);
  expect(api.downloadReportFile).not.toHaveBeenCalled();
  unmount();
});

it("failed jobs enter the failed stage without downloading", async () => {
  vi.mocked(api.getReportJob).mockResolvedValue({ ...preparing, status: "failed" });
  const { result, unmount } = renderHook(() => useReportJob());
  await act(async () => { await result.current.start("tax", params); await vi.advanceTimersByTimeAsync(1000); });
  expect(result.current.stage).toBe("failed");
  expect(api.downloadReportFile).not.toHaveBeenCalled();
  unmount();
});
