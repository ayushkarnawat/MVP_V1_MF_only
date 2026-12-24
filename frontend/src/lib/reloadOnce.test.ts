import { afterEach, describe, expect, it, vi } from "vitest";
import { reloadOnce } from "./reloadOnce";

describe("reloadOnce", () => {
  let cleanup: (() => void) | null = null;

  afterEach(() => {
    cleanup?.();
    cleanup = null;
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("reloads once when a piece of the app is missing", () => {
    const reload = vi.fn();
    cleanup = reloadOnce(reload);

    const event = new Event("vite:preloadError", { cancelable: true });
    window.dispatchEvent(event);

    expect(reload).toHaveBeenCalledTimes(1);
    expect(event.defaultPrevented).toBe(true);
  });

  it("does not reload again and again", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-24T10:00:00Z"));
    const reload = vi.fn();
    cleanup = reloadOnce(reload);

    const first = new Event("vite:preloadError", { cancelable: true });
    window.dispatchEvent(first);
    expect(reload).toHaveBeenCalledTimes(1);

    vi.advanceTimersByTime(30_000);
    const second = new Event("vite:preloadError", { cancelable: true });
    window.dispatchEvent(second);
    expect(reload).toHaveBeenCalledTimes(1);
    expect(second.defaultPrevented).toBe(false);
  });
});
