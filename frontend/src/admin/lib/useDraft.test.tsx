import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { useDraft } from "./useDraft";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
it("persists a draft across mounts and clears it", () => {
  const first = renderHook(() => useDraft("reason"));
  act(() => first.result.current[1]("Monthly update"));
  first.unmount();
  const next = renderHook(() => useDraft("reason"));
  expect(next.result.current[0]).toBe("Monthly update");
  act(() => next.result.current[2]());
  expect(next.result.current[0]).toBe("");
  expect(sessionStorage.getItem("reason")).toBeNull();
});
it("useDraft survives a throwing sessionStorage", () => {
  vi.stubGlobal("sessionStorage", {
    getItem: () => { throw new Error("Unavailable"); },
    setItem: () => { throw new Error("Unavailable"); },
    removeItem: () => { throw new Error("Unavailable"); },
  });
  const first = renderHook(() => useDraft("blocked-storage"));
  act(() => first.result.current[1]("Keep this reason"));
  first.unmount();
  const next = renderHook(() => useDraft("blocked-storage"));
  expect(next.result.current[0]).toBe("Keep this reason");
  act(() => next.result.current[2]());
  next.unmount();
  expect(renderHook(() => useDraft("blocked-storage")).result.current[0]).toBe("");
});
