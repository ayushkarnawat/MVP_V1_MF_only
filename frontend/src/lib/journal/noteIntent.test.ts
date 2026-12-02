import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { openNote, useNoteIntent } from "./noteIntent";
import type { EntrySource, NotePrefill } from "./noteIntent";
const prefill: NotePrefill = {
  typeKey: "fund_note", title: "Overlap observation", source: "overlap", eventId: "event-overlap",
  links: [{ kind: "scheme", targetId: "alpha", label: "Alpha Flexi Cap" }],
  factsBlock: { type: "factsBlock", attrs: { common_holdings: ["38%", "52%"] } },
};
afterEach(() => {
  const reset = renderHook(() => useNoteIntent()); act(() => reset.result.current.close());
  cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals();
});
it("openNote dispatches the exact contract event and editor JSON without making a request", () => {
  const listener = vi.fn(); const fetch = vi.fn(); vi.stubGlobal("fetch", fetch); window.addEventListener("unifolio:journal-note", listener);
  try { openNote(prefill); expect(listener).toHaveBeenCalledTimes(1); expect((listener.mock.calls[0][0] as CustomEvent<NotePrefill>).detail).toBe(prefill); expect(prefill.factsBlock?.type).toBe("factsBlock"); expect(fetch).not.toHaveBeenCalled(); }
  finally { window.removeEventListener("unifolio:journal-note", listener); }
});
it("the hook receives a browser event and closes the intent without saving a note", () => {
  const hook = renderHook(() => useNoteIntent()); expect(hook.result.current.prefill).toBeNull();
  act(() => { window.dispatchEvent(new CustomEvent("unifolio:journal-note", { detail: prefill })); });
  expect(hook.result.current.prefill).toEqual(prefill); act(() => hook.result.current.close()); expect(hook.result.current.prefill).toBeNull();
});
it("a lazy subscriber receives an intent opened before mounting", () => {
  openNote(prefill); const hook = renderHook(() => useNoteIntent()); expect(hook.result.current.prefill).toBe(prefill);
});
it("the latest entry point replaces the prior prefill and closing clears all subscribers", () => {
  const first = renderHook(() => useNoteIntent()); const second = renderHook(() => useNoteIntent());
  const sources: EntrySource[] = ["journal", "topbar", "fund_page", "row_menu", "transaction", "import", "overlap", "xray", "tax", "what_if", "folio_health", "contact", "suggestion", "review"];
  for (const source of sources) { act(() => openNote({ source, links: [] })); expect(first.result.current.prefill).toEqual({ source, links: [] }); expect(second.result.current.prefill).toEqual({ source, links: [] }); }
  act(() => first.result.current.close()); expect(second.result.current.prefill).toBeNull();
});
it("unmount removes the event listener", () => {
  const add = vi.spyOn(window, "addEventListener"); const remove = vi.spyOn(window, "removeEventListener"); const hook = renderHook(() => useNoteIntent());
  const subscription = add.mock.calls.find(([name]) => name === "unifolio:journal-note"); expect(subscription).toBeDefined();
  hook.unmount(); expect(remove).toHaveBeenCalledWith("unifolio:journal-note", subscription![1]);
});
