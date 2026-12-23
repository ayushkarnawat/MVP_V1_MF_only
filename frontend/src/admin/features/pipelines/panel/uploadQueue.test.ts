import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { intakeCollecting } from "./fixtures";
import type { PanelApi } from "./panelApi";
import { uploadQueue } from "./uploadQueue";
import { rememberSent } from "./folderPickup";
import { PanelApiError } from "./panelApi";
import type { LocalNote, PanelUpload, UploadResult } from "./types";

const flush = async () => { for (let n = 0; n < 12; n++) await Promise.resolve(); };
const file = (name: string) => new File(["x"], name, { lastModified: 123 });
const result: UploadResult = { duplicate: false, file: intakeCollecting.files[0], intake: intakeCollecting };
function setup(upload: PanelApi["upload"]) {
  const notes: LocalNote[] = [];
  const progress: PanelUpload[][] = [];
  const results: UploadResult[] = [];
  const queue = uploadQueue({ upload } as unknown as PanelApi, 42, "2026-12-31", null, {
    uploads: value => progress.push(value), note: value => notes.push(value),
    result: value => results.push(value), error: () => undefined,
  });
  return { queue, notes, progress, results };
}
beforeEach(() => localStorage.clear());
afterEach(() => vi.restoreAllMocks());

describe("upload queue", () => {
  it("resolves each file page at sending and strips query and fragment", async () => {
    const upload = vi.fn().mockResolvedValue(result);
    const resolve = vi.fn(async (input: File) => `https://house.example/${input.name}?secret=1#part`);
    const queue = uploadQueue({ upload } as unknown as PanelApi, 42, "2026-12-31", null, {
      uploads: () => undefined, note: () => undefined, result: () => undefined, error: () => undefined,
    }, resolve);
    queue.add([file("one.xlsx"), file("two.xlsx")]);
    await flush();
    expect(resolve).toHaveBeenCalledTimes(2);
    expect(upload.mock.calls.map(call => call[2])).toEqual(["https://house.example/one.xlsx", "https://house.example/two.xlsx"]);
    queue.dispose();
  });
  it("sends one at a time in arrival order, deduplicates and reaches 100", async () => {
    const releases: (() => void)[] = [];
    const names: string[] = [];
    const { queue, progress } = setup((_id, input, _url, onProgress) => new Promise(resolve => {
      names.push(input.name);
      releases.push(() => { onProgress(70); resolve(result); });
    }));
    queue.add([file("one.xlsx"), file("one.xlsx"), file("two.pdf")]);
    expect(names).toEqual(["one.xlsx"]);
    releases.shift()?.();
    await flush();
    expect(names).toEqual(["one.xlsx", "two.pdf"]);
    releases.shift()?.();
    await flush();
    expect(progress.some(rows => rows.some(row => row.name === "two.pdf" && row.pct === 100))).toBe(true);
    expect(progress.at(-1)).toEqual([]);
    queue.dispose();
  });

  it("continues after failure and retries only the named failed file", async () => {
    const sent: string[] = [];
    let failed = false;
    const { queue, notes } = setup(async (_id, input) => {
      sent.push(input.name);
      if (!failed) { failed = true; throw new Error("offline"); }
      return result;
    });
    queue.add([file("bad.xlsx"), file("good.xlsx")]);
    await flush();
    expect(sent).toEqual(["bad.xlsx", "good.xlsx"]);
    expect(notes).toContainEqual({ kind: "send_failed", name: "bad.xlsx" });
    queue.retry("bad.xlsx");
    await flush();
    expect(sent).toEqual(["bad.xlsx", "good.xlsx", "bad.xlsx"]);
    queue.dispose();
  });

  it("rejects invalid files before sending and uses the server duplicate label", async () => {
    const upload = vi.fn().mockResolvedValue({ ...result, duplicate: true });
    const { queue, notes } = setup(upload);
    const large = file("large.pdf");
    Object.defineProperty(large, "size", { value: 62_914_561 });
    queue.add([large, file("bad.tmp"), file("valid.XLSX")]);
    await flush();
    expect(upload).toHaveBeenCalledTimes(1);
    expect(notes).toEqual([
      { kind: "too_large", name: "large.pdf" }, { kind: "wrong_type", name: "bad.tmp" },
      { kind: "duplicate", name: "valid.XLSX", label: result.file.label },
    ]);
    queue.dispose();
  });

  it("remembers sent files across queues and periods are independent", async () => {
    const upload = vi.fn().mockResolvedValue(result);
    const first = setup(upload);
    first.queue.add([file("persist.xlsx")]);
    await flush();
    first.queue.dispose();
    const second = setup(upload);
    second.queue.add([file("persist.xlsx")]);
    await flush();
    expect(upload).toHaveBeenCalledTimes(1);
    expect(JSON.parse(localStorage.getItem("amc-sent") ?? "[]")).toContainEqual({ name: "persist.xlsx", size: 1, lastModified: 123, period: "2026-12-31", intake_id: 42 });
    second.queue.dispose();
    const next = uploadQueue({ upload } as unknown as PanelApi, 43, "2027-01-31", null, {
      uploads: () => undefined, note: () => undefined, result: () => undefined, error: () => undefined,
    });
    next.add([file("persist.xlsx")]);
    await flush();
    expect(upload).toHaveBeenCalledTimes(2);
    next.dispose();
  });

  it("aborts the running upload on disposal", async () => {
    let signal: AbortSignal | undefined;
    const { queue } = setup((_id, _file, _url, _progress, value) => {
      signal = value;
      return new Promise(() => undefined);
    });
    queue.add([file("abort.xlsx")]);
    queue.dispose();
    expect(signal?.aborted).toBe(true);
  });
});

it("sends a file to a different intake in the same period", async () => {
  const upload = vi.fn().mockResolvedValue(result);
  rememberSent(file("other-house.xlsx"), "2026-12-31", 43);
  const { queue } = setup(upload);
  queue.add([file("other-house.xlsx")]);
  await flush();
  expect(upload).toHaveBeenCalledTimes(1);
  queue.dispose();
});

it("checks sent rows again immediately before a waiting file sends", async () => {
  let release: ((value: UploadResult) => void) | undefined;
  const upload = vi.fn<PanelApi["upload"]>().mockImplementationOnce(() => new Promise(resolve => { release = resolve; })).mockResolvedValue(result);
  const { queue } = setup(upload);
  queue.add([file("first.xlsx"), file("elsewhere.xlsx")]);
  rememberSent(file("elsewhere.xlsx"), "2026-12-31", 42);
  release?.(result);
  await flush();
  expect(upload).toHaveBeenCalledTimes(1);
  queue.dispose();
});

it("replaces the failed same-name entry with the newer file", async () => {
  const upload = vi.fn().mockRejectedValue(new Error("offline"));
  const { queue } = setup(upload);
  queue.add([file("replace.xlsx")]);
  await flush();
  const newer = new File(["new"], "replace.xlsx", { lastModified: 124 });
  queue.add([newer]);
  await flush();
  queue.retry("replace.xlsx");
  await flush();
  expect(upload.mock.calls.map(call => call[1])).toEqual([file("replace.xlsx"), newer, newer]);
  expect(upload.mock.calls[2][1]).toBe(newer);
  queue.dispose();
});

it("pauses on 401 without losing the failed or waiting files", async () => {
  const upload = vi.fn().mockRejectedValueOnce(new PanelApiError(401, "key_invalid")).mockResolvedValue(result);
  const { queue } = setup(upload);
  queue.add([file("key.xlsx"), file("waiting.xlsx")]);
  await flush();
  expect(upload).toHaveBeenCalledTimes(1);
  queue.resume();
  await flush();
  expect(upload.mock.calls.map(call => call[1].name)).toEqual(["key.xlsx", "key.xlsx", "waiting.xlsx"]);
  queue.dispose();
});
