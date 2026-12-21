import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { useSavedFilter } from "./useSavedFilter";

afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it("saves a filter in localStorage across mounts and clears it", () => {
  const key = "ad2-saved-filter";
  localStorage.removeItem(key);
  const first = renderHook(() => useSavedFilter(key));
  expect(first.result.current[0]).toBe("");
  act(() => first.result.current[1]("held"));
  expect(localStorage.getItem(key)).toBe("held");
  first.unmount();
  const next = renderHook(() => useSavedFilter(key));
  expect(next.result.current[0]).toBe("held");
  act(() => next.result.current[2]());
  expect(next.result.current[0]).toBe("");
  expect(localStorage.getItem(key)).toBeNull();
});

it("useSavedFilter survives a throwing localStorage", () => {
  vi.spyOn(window, "localStorage", "get").mockImplementation(() => { throw new Error("Unavailable"); });
  const first = renderHook(() => useSavedFilter("ad2-blocked-filter"));
  expect(first.result.current[0]).toBe("");
  act(() => first.result.current[1]("changed"));
  first.unmount();
  const next = renderHook(() => useSavedFilter("ad2-blocked-filter"));
  expect(next.result.current[0]).toBe("changed");
  act(() => next.result.current[2]());
  next.unmount();
  expect(renderHook(() => useSavedFilter("ad2-blocked-filter")).result.current[0]).toBe("");
});

it("keeps a saved filter when writes and removals fail but reads return an old value", () => {
  vi.stubGlobal("localStorage", {
    getItem: () => "old",
    setItem: () => { throw new Error("Full"); },
    removeItem: () => { throw new Error("Unavailable"); },
  });
  const first = renderHook(() => useSavedFilter("ad2-write-failed"));
  expect(first.result.current[0]).toBe("old");
  act(() => first.result.current[1]("new"));
  first.unmount();
  const next = renderHook(() => useSavedFilter("ad2-write-failed"));
  expect(next.result.current[0]).toBe("new");
  act(() => next.result.current[2]());
  next.unmount();
  expect(renderHook(() => useSavedFilter("ad2-write-failed")).result.current[0]).toBe("");
});

it("changing the key loads and saves the other filter independently", () => {
  localStorage.setItem("ad2-first", "held");
  localStorage.setItem("ad2-second", "changed");
  const view = renderHook(({ filterKey }) => useSavedFilter(filterKey), { initialProps: { filterKey: "ad2-first" } });
  expect(view.result.current[0]).toBe("held");
  view.rerender({ filterKey: "ad2-second" });
  expect(view.result.current[0]).toBe("changed");
  act(() => view.result.current[1]("all"));
  expect(localStorage.getItem("ad2-first")).toBe("held");
  expect(localStorage.getItem("ad2-second")).toBe("all");
  act(() => view.result.current[2]());
  view.rerender({ filterKey: "ad2-first" });
  act(() => view.result.current[2]());
});
