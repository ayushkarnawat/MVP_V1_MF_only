import { act, renderHook } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useDebouncedValue } from "./useDebouncedValue";

afterEach(() => vi.useRealTimers());

describe("useDebouncedValue", () => {
  it("keeps the initial value and publishes only the latest value after 250 ms", () => {
    vi.useFakeTimers();
    const { result, rerender, unmount } = renderHook(
      ({ value, ms }) => useDebouncedValue(value, ms),
      { initialProps: { value: "m", ms: 250 } },
    );
    expect(result.current).toBe("m");
    rerender({ value: "me", ms: 250 });
    act(() => vi.advanceTimersByTime(200));
    rerender({ value: "meri", ms: 250 });
    act(() => vi.advanceTimersByTime(249));
    expect(result.current).toBe("m");
    act(() => vi.advanceTimersByTime(1));
    expect(result.current).toBe("meri");
    rerender({ value: "meridian", ms: 100 });
    act(() => vi.advanceTimersByTime(100));
    expect(result.current).toBe("meridian");
    rerender({ value: "pending", ms: 250 });
    unmount();
    expect(vi.getTimerCount()).toBe(0);
  });

  it("preserves generic values by reference", () => {
    const value = { query: "meri" };
    const { result } = renderHook(() => useDebouncedValue(value, 250));
    expect(result.current).toBe(value);
  });

  it("preserves function values without invoking them", () => {
    const value = vi.fn(() => "query");
    const { result } = renderHook(() => useDebouncedValue(value, 250));
    expect(result.current).toBe(value);
    expect(value).not.toHaveBeenCalled();
  });
});
