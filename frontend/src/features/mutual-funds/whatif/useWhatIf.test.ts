import { act, renderHook } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { sellStepBeacon } from "../fixtures/whatIfFixtures";
import { useWhatIf } from "./useWhatIf";
import type { WhatIfApi, WhatIfResult } from "./whatIfTypes";

function makeApi(runWhatIf = vi.fn<WhatIfApi["runWhatIf"]>()): WhatIfApi {
  return {
    runWhatIf,
    searchFunds: vi.fn().mockResolvedValue([]),
    saveWhatIfNote: vi.fn().mockResolvedValue({ note_id: "n1", link: "/portfolio/mutual-funds/journal?note=n1" }),
  };
}

afterEach(() => {
  vi.useRealTimers();
});

describe("useWhatIf", () => {
  it("result_stays_while_typing_before_debounce_fires", async () => {
    vi.useFakeTimers();
    let resolveNext!: (value: WhatIfResult) => void;
    const runWhatIf = vi.fn<WhatIfApi["runWhatIf"]>().mockImplementation(
      () => new Promise(resolve => { resolveNext = resolve; }),
    );
    const api = makeApi(runWhatIf);
    const { result } = renderHook(() => useWhatIf({ initial: sellStepBeacon, api }));

    expect(result.current.response).toEqual(sellStepBeacon.response);

    act(() => {
      result.current.setDraft({
        ...result.current.draft,
        sells: [{ ...result.current.draft.sells[0], value: "125000" }],
      });
    });

    expect(result.current.status).toBe("ready");
    expect(result.current.response).toEqual(sellStepBeacon.response);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });
    expect(result.current.status).toBe("loading");
    expect(result.current.response).toBeNull();

    const nextResponse: WhatIfResult = {
      ...sellStepBeacon.response,
      facts: ["Updated fact"],
    };
    await act(async () => {
      resolveNext(nextResponse);
    });

    expect(result.current.status).toBe("ready");
    expect(result.current.response).toEqual(nextResponse);
  });

  it("runs_600ms_after_last_key", async () => {
    vi.useFakeTimers();
    const runWhatIf = vi.fn<WhatIfApi["runWhatIf"]>().mockResolvedValue(sellStepBeacon.response);
    const api = makeApi(runWhatIf);
    const { result } = renderHook(() => useWhatIf({ initial: sellStepBeacon, api }));

    act(() => {
      result.current.setDraft({
        ...result.current.draft,
        sells: [{ ...result.current.draft.sells[0], value: "50000" }],
      });
    });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(599);
    });
    expect(runWhatIf).not.toHaveBeenCalled();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1);
    });
    expect(runWhatIf).toHaveBeenCalledTimes(1);
  });

  it("typing_1_12_125_issues_one_final_request", async () => {
    vi.useFakeTimers();
    const runWhatIf = vi.fn<WhatIfApi["runWhatIf"]>().mockResolvedValue(sellStepBeacon.response);
    const api = makeApi(runWhatIf);
    const { result } = renderHook(() => useWhatIf({ initial: sellStepBeacon, api }));

    for (const val of ["1", "12", "125"]) {
      act(() => {
        result.current.setDraft({
          ...result.current.draft,
          sells: [{ ...result.current.draft.sells[0], value: val }],
        });
      });
      await act(async () => {
        await vi.advanceTimersByTimeAsync(200);
      });
    }

    expect(runWhatIf).not.toHaveBeenCalled();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(400);
    });

    expect(runWhatIf).toHaveBeenCalledTimes(1);
    expect(runWhatIf.mock.calls[0][0].sells[0].value).toBe("125");
  });

  it("runNow cancels debounce and runs immediately", async () => {
    vi.useFakeTimers();
    const runWhatIf = vi.fn<WhatIfApi["runWhatIf"]>().mockResolvedValue(sellStepBeacon.response);
    const api = makeApi(runWhatIf);
    const { result } = renderHook(() => useWhatIf({ initial: sellStepBeacon, api }));

    act(() => {
      result.current.setDraft({
        ...result.current.draft,
        sells: [{ ...result.current.draft.sells[0], value: "125" }],
      });
    });
    expect(runWhatIf).not.toHaveBeenCalled();

    await act(async () => {
      result.current.runNow();
    });
    expect(runWhatIf).toHaveBeenCalledTimes(1);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(600);
    });
    expect(runWhatIf).toHaveBeenCalledTimes(1);
  });
});
