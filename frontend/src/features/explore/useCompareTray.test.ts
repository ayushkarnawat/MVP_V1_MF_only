import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { COMPARE_TRAY_STORAGE_KEY as KEY, resetCompareTrayForTests, useCompareTray } from "./useCompareTray";

beforeEach(() => resetCompareTrayForTests());
afterEach(() => { vi.restoreAllMocks(); resetCompareTrayForTests(); });

it("starts empty", () => {
  const { result } = renderHook(useCompareTray);
  expect(result.current).toMatchObject({ ids: [], count: 0, max: 3, full: false, href: null });
});
it("adds up to three in order against the current store", () => {
  const { result } = renderHook(useCompareTray);
  act(() => { const add = result.current.add; expect(add(" b ")).toBe("added"); expect(add("a")).toBe("added"); expect(add("c")).toBe("added"); });
  expect(result.current.ids).toEqual(["b", "a", "c"]);
  expect(result.current.count).toBe(3);
  expect(result.current.has("a")).toBe(true);
  expect(result.current.has("absent")).toBe(false);
});
it("returns full at three and leaves storage and ids untouched on a fourth add", () => {
  const { result } = renderHook(useCompareTray);
  act(() => result.current.replace(["a", "b", "c"]));
  const previous = result.current;
  const write = vi.spyOn(window.sessionStorage, "setItem");
  act(() => { expect(result.current.add("d")).toBe("full"); });
  expect(result.current).toBe(previous);
  expect(result.current.full).toBe(true);
  expect(write).not.toHaveBeenCalled();
});
it("returns duplicate for a repeated or blank id", () => {
  const { result } = renderHook(useCompareTray);
  act(() => result.current.add("a"));
  const previous = result.current;
  act(() => { expect(result.current.add(" a ")).toBe("duplicate"); expect(result.current.add("  ")).toBe("duplicate"); });
  expect(result.current).toBe(previous);
});
it("removes a fund and frees a slot", () => {
  const { result } = renderHook(useCompareTray);
  act(() => result.current.replace(["a", "b", "c"]));
  act(() => result.current.remove("b"));
  expect(result.current.ids).toEqual(["a", "c"]);
  expect(result.current.full).toBe(false);
  act(() => { expect(result.current.add("d")).toBe("added"); });
});
it("has a compare href only from two funds", () => {
  const { result } = renderHook(useCompareTray);
  expect(result.current.href).toBeNull();
  act(() => result.current.add("a"));
  expect(result.current.href).toBeNull();
  act(() => result.current.add("b"));
  expect(result.current.href).toBe("/explore/compare?ids=a,b");
});
it("shares one tray between two consumers", () => {
  const first = renderHook(useCompareTray); const second = renderHook(useCompareTray);
  act(() => first.result.current.add("a"));
  expect(second.result.current.ids).toEqual(["a"]);
  expect(second.result.current).toBe(first.result.current);
});
it("survives unmount and rereads session storage on a new mount", () => {
  const first = renderHook(useCompareTray);
  act(() => first.result.current.add("a")); first.unmount();
  expect(JSON.parse(sessionStorage.getItem(KEY)!)).toEqual(["a"]);
  resetCompareTrayForTests({ rereadStorage: true });
  expect(renderHook(useCompareTray).result.current.ids).toEqual(["a"]);
});
it("reads stored garbage as an empty tray", () => {
  for (const garbage of ["not json", "{}", "[1, 2]"]) {
    sessionStorage.setItem(KEY, garbage); resetCompareTrayForTests({ rereadStorage: true });
    const view = renderHook(useCompareTray); expect(view.result.current.ids).toEqual([]); view.unmount();
  }
});
it("works in memory when session storage throws", () => {
  // setupTests replaces sessionStorage with a plain object, so prototype spies cannot intercept it.
  vi.spyOn(window.sessionStorage, "getItem").mockImplementation(() => { throw new Error("blocked"); });
  vi.spyOn(window.sessionStorage, "setItem").mockImplementation(() => { throw new Error("blocked"); });
  resetCompareTrayForTests({ rereadStorage: true });
  const { result } = renderHook(useCompareTray);
  act(() => result.current.add("a")); expect(result.current.ids).toEqual(["a"]);
  act(() => result.current.remove("a")); expect(result.current.ids).toEqual([]);
});
it("normalises replacement ids before taking the first three", () => {
  const { result } = renderHook(useCompareTray);
  act(() => result.current.replace(["a", "a", "b", "c", "d"]));
  expect(result.current.ids).toEqual(["a", "b", "c"]);
});
it("clears the tray and removes its stored key", () => {
  const { result } = renderHook(useCompareTray);
  act(() => result.current.add("a")); act(() => result.current.clear());
  expect(result.current.ids).toEqual([]); expect(sessionStorage.getItem(KEY)).toBeNull();
});
it("keeps snapshot identity and does not notify on an absent remove", () => {
  const render = vi.fn();
  const { result } = renderHook(() => { render(); return useCompareTray(); });
  const previous = result.current; const calls = render.mock.calls.length;
  act(() => result.current.remove("absent"));
  expect(result.current).toBe(previous); expect(render).toHaveBeenCalledTimes(calls);
});
it("clearCompareTray empties the store and removes the stored key", async () => {
  const { clearCompareTray } = await import("./useCompareTray");
  const { result } = renderHook(useCompareTray);
  act(() => result.current.replace(["a", "b"]));
  expect(window.sessionStorage.getItem(KEY)).not.toBeNull();
  act(() => clearCompareTray());
  expect(result.current.ids).toEqual([]);
  expect(window.sessionStorage.getItem(KEY)).toBeNull();
});
