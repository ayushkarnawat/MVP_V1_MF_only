import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "./api";
import { fxBellFour } from "./fixtures";
import { useNotifications } from "./useNotifications";

vi.mock("./api");
vi.mock("../auth/session", () => ({ getToken: () => "hook-token" }));
beforeEach(() => {
  vi.mocked(api.listNotifications).mockResolvedValue(fxBellFour);
  vi.mocked(api.getUnreadCount).mockResolvedValue({ count: 2 });
  vi.mocked(api.markRead).mockResolvedValue();
  vi.mocked(api.markAllRead).mockResolvedValue();
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.clearAllMocks(); });

describe("useNotifications store", () => {
  it("loads items and the account unread count, sharing a request for the same limit", async () => {
    const a = renderHook(() => useNotifications({ limit: 4 }));
    const b = renderHook(() => useNotifications({ limit: 4 }));
    expect(a.result.current.status).toBe("loading");
    await waitFor(() => expect(b.result.current.status).toBe("ready"));
    expect(a.result.current.items).toEqual(fxBellFour);
    expect(a.result.current.unread).toBe(2);
    expect(api.listNotifications).toHaveBeenCalledExactlyOnceWith({ limit: 4 });
  });
  it("refreshes bell and page stores after read and read-all", async () => {
    const bell = renderHook(() => useNotifications({ limit: 4 }));
    const page = renderHook(() => useNotifications());
    await waitFor(() => expect(page.result.current.status).toBe("ready"));
    vi.mocked(api.listNotifications).mockResolvedValue(fxBellFour.map(item => ({ ...item, read_at: "2026-12-01T12:00:00Z" })));
    vi.mocked(api.getUnreadCount).mockResolvedValue({ count: 0 });
    await act(() => bell.result.current.markRead(fxBellFour[0].id));
    await waitFor(() => expect(page.result.current.unread).toBe(0));
    expect(api.markRead).toHaveBeenCalledWith(fxBellFour[0].id);
    await act(() => page.result.current.markAllRead());
    expect(api.markAllRead).toHaveBeenCalledOnce();
    expect(bell.result.current.items.every(item => item.read_at !== null)).toBe(true);
  });
  it("exposes load errors and supports an explicit retry", async () => {
    vi.mocked(api.listNotifications).mockRejectedValueOnce(new Error("offline"));
    const { result } = renderHook(() => useNotifications());
    await waitFor(() => expect(result.current.status).toBe("error"));
    act(() => result.current.reload());
    await waitFor(() => expect(result.current.status).toBe("ready"));
  });
  it("propagates failed read mutations without clearing unread state", async () => {
    const { result } = renderHook(() => useNotifications());
    await waitFor(() => expect(result.current.status).toBe("ready"));
    vi.mocked(api.markRead).mockRejectedValueOnce(new Error("offline"));
    await expect(result.current.markRead("n-1")).rejects.toThrow("offline");
    expect(result.current.unread).toBe(2);
  });
  it("refreshes on focus only once 60 seconds have elapsed and detaches on unmount", async () => {
    let now = 1_000_000;
    vi.spyOn(Date, "now").mockImplementation(() => now);
    const { result, unmount } = renderHook(() => useNotifications());
    await waitFor(() => expect(result.current.status).toBe("ready"));
    now += 59_999;
    act(() => window.dispatchEvent(new Event("focus")));
    expect(api.listNotifications).toHaveBeenCalledTimes(1);
    now += 1;
    act(() => window.dispatchEvent(new Event("focus")));
    await waitFor(() => expect(api.listNotifications).toHaveBeenCalledTimes(2));
    unmount();
    now += 60_000;
    window.dispatchEvent(new Event("focus"));
    expect(api.listNotifications).toHaveBeenCalledTimes(2);
  });
});
