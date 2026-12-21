import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { getFreshness } from "./api";
import { fxAllCurrent, fxPriyaOutdated } from "./fixtures";
import type { FreshnessResponse } from "./types";
import { useFreshness } from "./useFreshness";

const session = vi.hoisted(() => ({ current: "test-account-a" as string | null }));
vi.mock("@/features/auth/session", () => ({ getToken: () => session.current }));
vi.mock("./api", () => ({ getFreshness: vi.fn() }));
beforeEach(() => { session.current = "test-account-a"; vi.mocked(getFreshness).mockResolvedValue(fxAllCurrent); });
afterEach(() => { cleanup(); vi.resetAllMocks(); });
describe("useFreshness shared store", () => {
  it("shares_one_account_request_between_consumers", async () => {
    const a = renderHook(() => useFreshness());
    const b = renderHook(() => useFreshness());
    expect(a.result.current.status).toBe("loading");
    await waitFor(() => expect(b.result.current.status).toBe("ready"));
    expect(a.result.current.data).toEqual(fxAllCurrent);
    expect(getFreshness).toHaveBeenCalledOnce();
    vi.mocked(getFreshness).mockResolvedValue(fxPriyaOutdated);
    act(() => a.result.current.reload());
    await waitFor(() => expect(b.result.current.data).toEqual(fxPriyaOutdated));
    expect(getFreshness).toHaveBeenCalledTimes(2);
  });
  it("exposes_errors_and_retries", async () => {
    vi.mocked(getFreshness).mockRejectedValueOnce(new Error("offline"));
    const { result } = renderHook(() => useFreshness());
    await waitFor(() => expect(result.current.status).toBe("error"));
    act(() => result.current.reload());
    await waitFor(() => expect(result.current.status).toBe("ready"));
  });
  it("does_not_publish_an_older_reload_over_a_newer_one", async () => {
    let release: (data: FreshnessResponse) => void = () => {};
    vi.mocked(getFreshness).mockReturnValueOnce(new Promise(resolve => { release = resolve; }));
    const { result } = renderHook(() => useFreshness());
    act(() => result.current.reload());
    await waitFor(() => expect(result.current.data).toEqual(fxAllCurrent));
    await act(async () => { release(fxPriyaOutdated); });
    expect(result.current.data).toEqual(fxAllCurrent);
  });
  it("clears_old_account_data_when_the_session_changes", async () => {
    const { result, rerender } = renderHook(() => useFreshness());
    await waitFor(() => expect(result.current.status).toBe("ready"));
    session.current = null;
    rerender();
    expect(result.current.data).toBeNull();
    expect(getFreshness).toHaveBeenCalledOnce();
    session.current = "test-account-b";
    vi.mocked(getFreshness).mockResolvedValue(fxPriyaOutdated);
    rerender();
    await waitFor(() => expect(result.current.data).toEqual(fxPriyaOutdated));
  });
});
