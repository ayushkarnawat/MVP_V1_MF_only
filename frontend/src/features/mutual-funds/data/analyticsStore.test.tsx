import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ANALYTICS_SECTION_NAMES, type AnalyticsScopeResponse } from "../types";
import { analyticsStore, useMfAnalytics } from "./analyticsStore";

const auth = vi.hoisted(() => ({ token: "tok-alice" }));
const scopeState = vi.hoisted(() => ({
  viewMode: "aggregate" as "aggregate" | "member",
  memberId: null as string | null,
}));

vi.mock("../../auth/session", () => ({
  getToken: () => auth.token,
}));

vi.mock("../../../shell/scope/ScopeContext", () => ({
  useScope: () => scopeState,
}));

const getAnalyticsScopeMock = vi.fn<(scope: string) => Promise<AnalyticsScopeResponse>>();
const retryAnalyticsScopeMock = vi.fn<(scope: string) => Promise<unknown>>();

vi.mock("../api", () => ({
  getAnalyticsScope: (scope: string) => getAnalyticsScopeMock(scope),
  retryAnalyticsScope: (scope: string) => retryAnalyticsScopeMock(scope),
}));

function unsettledResponse(
  overrides: Partial<AnalyticsScopeResponse["sections"]> = {},
  recomputing = true,
): AnalyticsScopeResponse {
  return {
    scope: "aggregate",
    recomputing,
    sections: { ...overrides },
  };
}

function settledSections(): AnalyticsScopeResponse["sections"] {
  const out: AnalyticsScopeResponse["sections"] = {};
  for (const name of ANALYTICS_SECTION_NAMES) {
    out[name] = {
      payload: { ok: true } as never,
      computed_at: "2026-12-24T00:00:00Z",
      failed_at: null,
    };
  }
  return out;
}

function setVisibility(state: DocumentVisibilityState) {
  Object.defineProperty(document, "visibilityState", {
    configurable: true,
    get: () => state,
  });
  document.dispatchEvent(new Event("visibilitychange"));
}

beforeEach(() => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2026-12-24T10:00:00Z"));
  auth.token = "tok-alice";
  scopeState.viewMode = "aggregate";
  scopeState.memberId = null;
  setVisibility("visible");
  getAnalyticsScopeMock.mockReset();
  retryAnalyticsScopeMock.mockReset().mockResolvedValue({});
  analyticsStore.invalidate();
});

afterEach(() => {
  analyticsStore.invalidate();
  setVisibility("visible");
  vi.useRealTimers();
});

describe("analyticsStore LT-10 polling", () => {
  it("asks every 3 seconds for the first 2 minutes, as today, then every 15 seconds", async () => {
    getAnalyticsScopeMock.mockImplementation(async () => unsettledResponse());
    const unsub = analyticsStore.subscribe("combined", () => {});

    await vi.advanceTimersByTimeAsync(0);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(1);

    // Every 3s for 120s => 40 more calls (at 3s, 6s, ..., 120s)
    await vi.advanceTimersByTimeAsync(120_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(41);

    // At 120s elapsed, next poll is in 15s (not 3s)
    await vi.advanceTimersByTimeAsync(12_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(41);

    await vi.advanceTimersByTimeAsync(3_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(42);

    await vi.advanceTimersByTimeAsync(15_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(43);

    unsub();
  });

  it("a rebuild of 25, 40, 60 or 110 seconds shows no later than with a fixed 3 seconds", async () => {
    for (const rebuildSec of [25, 40, 60, 110]) {
      analyticsStore.invalidate();
      getAnalyticsScopeMock.mockReset();

      const startMs = Date.now();
      getAnalyticsScopeMock.mockImplementation(async () => {
        const elapsedSec = (Date.now() - startMs) / 1000;
        if (elapsedSec >= rebuildSec) {
          return {
            scope: "aggregate",
                    recomputing: false,
            sections: settledSections(),
          };
        }
        return unsettledResponse();
      });

      const unsub = analyticsStore.subscribe("combined", () => {});
      await vi.advanceTimersByTimeAsync(0);

      const expectedTickSec = Math.ceil(rebuildSec / 3) * 3;
      await vi.advanceTimersByTimeAsync(expectedTickSec * 1000);
      expect(analyticsStore.getSnapshot("combined").recomputing).toBe(false);
      expect(analyticsStore.getSnapshot("combined").sections.allocation?.payload).not.toBeNull();
      unsub();
    }
  });

  it("asks nothing while the browser tab is hidden, and at once when it is visible again", async () => {
    getAnalyticsScopeMock.mockImplementation(async () => unsettledResponse());
    const unsub = analyticsStore.subscribe("combined", () => {});

    await vi.advanceTimersByTimeAsync(0);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(1);

    setVisibility("hidden");
    await vi.advanceTimersByTimeAsync(30_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(1);

    setVisibility("visible");
    await vi.advanceTimersByTimeAsync(0);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(2);

    // Hidden time did not count towards the 2-minute fast window, so next poll is still 3s
    await vi.advanceTimersByTimeAsync(3_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(3);

    unsub();
  });

  it("after 10 minutes unfinished sections count as failed and asking stops", async () => {
    const doneSection = {
      payload: { ok: true } as never,
      computed_at: "2026-12-24T10:00:00Z",
      failed_at: null,
    };
    getAnalyticsScopeMock.mockImplementation(async () =>
      unsettledResponse({ allocation: doneSection }, true),
    );

    const unsub = analyticsStore.subscribe("combined", () => {});
    await vi.advanceTimersByTimeAsync(600_000);

    const snap = analyticsStore.getSnapshot("combined");
    expect(snap.recomputing).toBe(false);
    expect(snap.sections.allocation?.payload).toEqual({ ok: true });
    expect(snap.sections.allocation?.failed_at).toBeNull();
    expect(snap.sections.valuation?.failed_at).not.toBeNull();

    const callsAtGiveUp = getAnalyticsScopeMock.mock.calls.length;
    await vi.advanceTimersByTimeAsync(60_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(callsAtGiveUp);

    unsub();
  });

  it("Retry starts a new 10 minutes, at 3 seconds", async () => {
    getAnalyticsScopeMock.mockImplementation(async () => unsettledResponse());
    const { result, unmount } = renderHook(() => useMfAnalytics("allocation"));

    await vi.advanceTimersByTimeAsync(600_000);
    expect(result.current.status).toBe("failed");

    const callsBeforeRetry = getAnalyticsScopeMock.mock.calls.length;
    act(() => {
      result.current.retry();
    });
    await vi.advanceTimersByTimeAsync(0);
    expect(retryAnalyticsScopeMock).toHaveBeenCalledWith("combined");
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(callsBeforeRetry + 1);

    // Polling is back at 3 seconds
    await vi.advanceTimersByTimeAsync(3_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(callsBeforeRetry + 2);

    unmount();
  });

  it("a new import starts at 3 seconds again", async () => {
    getAnalyticsScopeMock.mockImplementation(async () => unsettledResponse());
    const unsub = analyticsStore.subscribe("combined", () => {});

    // Advance past 2 minutes into 15-second polling
    await vi.advanceTimersByTimeAsync(120_000);
    const callsAt2Min = getAnalyticsScopeMock.mock.calls.length;

    // New import invalidates the store
    analyticsStore.invalidate();
    unsub();

    const unsub2 = analyticsStore.subscribe("combined", () => {});
    await vi.advanceTimersByTimeAsync(0);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(callsAt2Min + 1);

    await vi.advanceTimersByTimeAsync(3_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(callsAt2Min + 2);

    unsub2();
  });

  it("waits are kept per person and scope", async () => {
    getAnalyticsScopeMock.mockImplementation(async () => unsettledResponse());

    // Alice on combined: advance 120s so Alice+combined is now in 15s slow polling
    auth.token = "tok-alice";
    const unsubAliceCombined = analyticsStore.subscribe("combined", () => {});
    await vi.advanceTimersByTimeAsync(120_000);
    const callsBefore = getAnalyticsScopeMock.mock.calls.length;

    // Alice on member-1 starts fresh at 3s
    const unsubAliceMember = analyticsStore.subscribe("member-1", () => {});
    await vi.advanceTimersByTimeAsync(0);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(callsBefore + 1);

    // Bob on combined starts fresh at 3s
    auth.token = "tok-bob";
    const unsubBobCombined = analyticsStore.subscribe("combined", () => {});
    await vi.advanceTimersByTimeAsync(0);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(callsBefore + 2);

    // After 3s, Alice+member-1 and Bob+combined both poll, while Alice+combined waits 15s
    await vi.advanceTimersByTimeAsync(3_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(callsBefore + 4);

    unsubAliceCombined();
    unsubAliceMember();
    unsubBobCombined();
  });

  it("leaving the page stops the questions", async () => {
    getAnalyticsScopeMock.mockImplementation(async () => unsettledResponse());
    const unsub = analyticsStore.subscribe("combined", () => {});

    await vi.advanceTimersByTimeAsync(0);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(1);

    unsub();
    await vi.advanceTimersByTimeAsync(30_000);
    expect(getAnalyticsScopeMock).toHaveBeenCalledTimes(1);
  });
});
