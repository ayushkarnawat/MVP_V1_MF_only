import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { API_BASE_URL, ApiError } from "../../../lib/apiClient";
import { useAutosave } from "./useAutosave";
import { ALPHA_NOTE } from "../fixtures";
import type { NoteChanges } from "../types";
const original: NoteChanges = { title: ALPHA_NOTE.title, body_doc: ALPHA_NOTE.body_json };
const edited: NoteChanges = { ...original, title: "Review after six months" };
beforeEach(() => { vi.useFakeTimers(); localStorage.clear(); vi.spyOn(navigator, "onLine", "get").mockReturnValue(true); });
afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
it("saves only after one second idle, sends editor JSON and advances the expected version", async () => {
  const save = vi.fn().mockResolvedValue({ ...ALPHA_NOTE, version: 4 });
  const hook = renderHook(({ changes }) => useAutosave({ noteId: ALPHA_NOTE.id, changes, version: 3, save }), { initialProps: { changes: original } });
  await act(() => vi.advanceTimersByTimeAsync(2000));
  expect(save).not.toHaveBeenCalled();
  hook.rerender({ changes: edited });
  await act(() => vi.advanceTimersByTimeAsync(999));
  expect(save).not.toHaveBeenCalled();
  await act(() => vi.advanceTimersByTimeAsync(1));
  expect(save).toHaveBeenCalledWith(ALPHA_NOTE.id, { ...edited, expected_version: 3 });
  expect(hook.result.current.state).toBe("saved");
  hook.rerender({ changes: { ...edited, title: "One more observation" } });
  await act(() => vi.advanceTimersByTimeAsync(1000));
  expect(save).toHaveBeenLastCalledWith(ALPHA_NOTE.id, expect.objectContaining({ expected_version: 4 }));
});
it("debounces repeated changes and never saves an empty draft", async () => {
  const save = vi.fn().mockResolvedValue({ ...ALPHA_NOTE, version: 4 });
  const hook = renderHook(({ changes }) => useAutosave({ noteId: ALPHA_NOTE.id, changes, version: 3, save }), { initialProps: { changes: original } });
  hook.rerender({ changes: edited });
  await act(() => vi.advanceTimersByTimeAsync(700));
  hook.rerender({ changes: { ...edited, title: "Newest edit" } });
  await act(() => vi.advanceTimersByTimeAsync(700));
  expect(save).not.toHaveBeenCalled();
  await act(() => vi.advanceTimersByTimeAsync(300));
  expect(save).toHaveBeenCalledOnce();
  hook.rerender({ changes: { title: " ", body_doc: { type: "doc", content: [{ type: "paragraph" }] } } });
  await act(() => vi.advanceTimersByTimeAsync(1000));
  expect(save).toHaveBeenCalledOnce();
});
it("keeps journal-draft:<id> offline and replays it on reconnect", async () => {
  vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
  const save = vi.fn().mockResolvedValue({ ...ALPHA_NOTE, version: 4 });
  const hook = renderHook(({ changes }) => useAutosave({ noteId: ALPHA_NOTE.id, changes, version: 3, save }), { initialProps: { changes: original } });
  hook.rerender({ changes: edited });
  await act(() => vi.advanceTimersByTimeAsync(1000));
  expect(hook.result.current.state).toBe("offline");
  expect(JSON.parse(localStorage.getItem(`journal-draft:${ALPHA_NOTE.id}`)!)).toEqual({ changes: edited, expected_version: 3 });
  expect(save).not.toHaveBeenCalled();
  vi.spyOn(navigator, "onLine", "get").mockReturnValue(true);
  await act(async () => { window.dispatchEvent(new Event("online")); await vi.advanceTimersByTimeAsync(1000); });
  expect(save).toHaveBeenCalledWith(ALPHA_NOTE.id, { ...edited, expected_version: 3 });
  expect(localStorage.getItem(`journal-draft:${ALPHA_NOTE.id}`)).toBeNull();
});
it("storage failures do not crash autosave", async () => {
  vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("unavailable"); });
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("full"); });
  const save = vi.fn().mockResolvedValue({ ...ALPHA_NOTE, version: 4 });
  const hook = renderHook(({ changes }) => useAutosave({ noteId: ALPHA_NOTE.id, changes, version: 3, save }), { initialProps: { changes: original } });
  hook.rerender({ changes: edited });
  await act(() => vi.advanceTimersByTimeAsync(1000));
  expect(hook.result.current.state).toBe("saved");
});
it("409 preserves the local edit and exposes the current server note for the merge prompt", async () => {
  const newer = { ...ALPHA_NOTE, version: 4, title: "Changed in another tab" };
  const save = vi.fn().mockRejectedValue(new ApiError(409, { code: "stale", current: newer }));
  const hook = renderHook(({ changes }) => useAutosave({ noteId: ALPHA_NOTE.id, changes, version: 3, save }), { initialProps: { changes: original } });
  hook.rerender({ changes: edited });
  await act(() => vi.advanceTimersByTimeAsync(1000));
  expect(hook.result.current.state).toBe("conflict");
  expect(hook.result.current.conflict).toEqual(newer);
  expect(JSON.parse(localStorage.getItem(`journal-draft:${ALPHA_NOTE.id}`)!).changes).toEqual(edited);
  await act(async () => { window.dispatchEvent(new Event("online")); await vi.advanceTimersByTimeAsync(1000); });
  expect(save).toHaveBeenCalledOnce();
});
it("a remounted editor recovers the offline draft and never confuses two note IDs", async () => {
  localStorage.setItem(`journal-draft:${ALPHA_NOTE.id}`, JSON.stringify({ changes: edited, expected_version: 3 }));
  const save = vi.fn().mockResolvedValue({ ...ALPHA_NOTE, version: 4 });
  const hook = renderHook(({ noteId }) => useAutosave({ noteId, changes: original, version: 3, save }), { initialProps: { noteId: ALPHA_NOTE.id } });
  expect(hook.result.current.recoveredDraft).toEqual(edited);
  hook.rerender({ noteId: "different-note" });
  await act(() => vi.advanceTimersByTimeAsync(1000));
  expect(save).not.toHaveBeenCalled();
  expect(hook.result.current.recoveredDraft).toBeNull();
});

it("undoing to the saved value cancels an older pending edit", async () => {
  const save = vi.fn().mockResolvedValue({ ...ALPHA_NOTE, version: 4 });
  const hook = renderHook(({ changes }) => useAutosave({ noteId: ALPHA_NOTE.id, changes, version: 3, save }), { initialProps: { changes: original } });
  hook.rerender({ changes: edited });
  await act(() => vi.advanceTimersByTimeAsync(500));
  hook.rerender({ changes: original });
  await act(() => vi.advanceTimersByTimeAsync(1000));
  expect(save).not.toHaveBeenCalled();
  expect(localStorage.getItem(`journal-draft:${ALPHA_NOTE.id}`)).toBeNull();
});

it("the default save sends JSON and expected_version through the Journal API", async () => {
  const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({ ...ALPHA_NOTE, version: 4 })));
  vi.stubGlobal("fetch", fetcher);
  const hook = renderHook(({ changes }) => useAutosave({ noteId: ALPHA_NOTE.id, changes, version: 3 }), { initialProps: { changes: original } });
  hook.rerender({ changes: edited });
  await act(() => vi.advanceTimersByTimeAsync(1000));
  const [url, init] = fetcher.mock.calls[0];
  expect(url).toBe(`${API_BASE_URL}/journal/notes/${ALPHA_NOTE.id}`);
  expect(init.method).toBe("PUT");
  expect(init.cache).toBe("no-store");
  expect(JSON.parse(init.body)).toEqual({ ...edited, expected_version: 3 });
  expect(JSON.parse(init.body).body_doc.type).toBe("doc");
});
