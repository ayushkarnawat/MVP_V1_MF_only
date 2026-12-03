import { act, renderHook, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { comparePdf, familyScope, sellStepBeacon } from "../fixtures/whatIfFixtures";
import { useWhatIf } from "./useWhatIf";
import { ScopeContext } from "../../../shell/scope/ScopeContext";
import type { ScopeValue } from "../../../shell/scope/scopeTypes";
import type { WhatIfApi, WhatIfResult } from "./whatIfTypes";
import { getHoldingsBundle } from "../api";
import * as holdingsFixtures from "../fixtures";

vi.mock("../api", () => ({ getHoldingsBundle: vi.fn() }));

it("loads the selected member's real holdings for the live sale selector", async () => {
  vi.mocked(getHoldingsBundle).mockResolvedValue({ holdings: holdingsFixtures.holdings(), xirr: {} } as Awaited<ReturnType<typeof getHoldingsBundle>>);
  const { result } = renderHook(() => useWhatIf({ initial: sellStepBeacon, api: api(), loadHoldings: true }));
  await waitFor(() => expect(result.current.holdings.length).toBeGreaterThan(0));
  expect(getHoldingsBundle).toHaveBeenCalledWith({ viewMode: "member", memberId: sellStepBeacon.member.id }, expect.any(AbortSignal));
  expect(result.current.holdings[0]).toMatchObject({ scheme_id: holdingsFixtures.holdings()[0].scheme_id, lots: [] });
});

function api() {
  return { runWhatIf: vi.fn<WhatIfApi["runWhatIf"]>().mockResolvedValue(sellStepBeacon.response), searchFunds: vi.fn().mockResolvedValue([]), saveWhatIfNote: vi.fn().mockResolvedValue({ note_id: "n1", link: "/journal?note=n1" }) };
}

it("clears a completed comparison during recalculation and after clearing the sale", async () => {
  const transport = api();
  transport.runWhatIf.mockResolvedValueOnce(comparePdf.response);
  const { result } = renderHook(() => useWhatIf({ initial: comparePdf, api: transport, debounceMs: 0 }));
  act(() => result.current.setDraft({ ...result.current.draft, keepCagr: "12" }));
  await waitFor(() => expect(result.current.response?.result).toBeTruthy());
  transport.runWhatIf.mockImplementationOnce(() => new Promise(() => {}));
  act(() => result.current.setDraft({ ...result.current.draft, keepCagr: "13" }));
  expect(result.current.status).toBe("loading");
  expect(result.current.response).toBeNull();
  await act(async () => { await result.current.saveJournal(); });
  expect(transport.saveWhatIfNote).not.toHaveBeenCalled();
  act(() => result.current.setDraft({ ...result.current.draft, sells: [] }));
  expect(result.current.request).toBeNull();
  expect(result.current.response).toBeNull();
});

it("keeps the entry fund after picking a member in family scope", () => {
  window.history.replaceState(null, "", "/portfolio/mutual-funds/what-if?sell=entry-fund");
  try {
    const { result } = renderHook(() => useWhatIf({ initial: familyScope, api: api() }));
    act(() => result.current.pickMember(familyScope.members[0].id));
    expect(result.current.draft.sells).toEqual([{ scheme_id: "entry-fund", folio_id: null, by: "amount", value: "" }]);
  } finally { window.history.replaceState(null, "", "/"); }
});

it("posts edited decimal strings, cancels stale requests and ignores late responses", async () => {
  const transport = api();
  let finishOld!: (result: WhatIfResult) => void;
  transport.runWhatIf.mockImplementationOnce(() => new Promise(resolve => { finishOld = resolve; }));
  const { result, unmount } = renderHook(() => useWhatIf({ initial: sellStepBeacon, api: transport, debounceMs: 0 }));
  expect(transport.runWhatIf).not.toHaveBeenCalled();
  act(() => result.current.setDraft({ ...result.current.draft, sells: [{ ...sellStepBeacon.draft.sells[0], value: "123456.789" }] }));
  await waitFor(() => expect(transport.runWhatIf).toHaveBeenCalledTimes(1));
  const signal = transport.runWhatIf.mock.calls[0][1];
  expect(transport.runWhatIf.mock.calls[0][0].sells[0].value).toBe("123456.789");
  act(() => result.current.setDraft({ ...result.current.draft, sells: [{ ...sellStepBeacon.draft.sells[0], value: "200000" }] }));
  await waitFor(() => expect(transport.runWhatIf).toHaveBeenCalledTimes(2));
  expect(signal?.aborted).toBe(true);
  await act(async () => finishOld({ ...comparePdf.response, facts: ["stale"] }));
  expect(result.current.response?.facts).not.toContain("stale");
  unmount();
});

it("requires a member in family scope and clears the previous member's sale", () => {
  const transport = api();
  const { result } = renderHook(() => useWhatIf({ initial: familyScope, api: transport, debounceMs: 0 }));
  expect(result.current.request).toBeNull();
  act(() => result.current.pickMember(familyScope.members[1].id));
  expect(result.current.member?.id).toBe(familyScope.members[1].id);
  expect(result.current.draft.sells).toEqual([]);
  expect(result.current.draft.keepCagr).toBe("");
  expect(transport.runWhatIf).not.toHaveBeenCalled();
});

it("converts typed percentages exactly and saves the current successful request", async () => {
  const transport = api();
  transport.runWhatIf.mockResolvedValue(comparePdf.response);
  const { result } = renderHook(() => useWhatIf({ initial: comparePdf, api: transport, debounceMs: 0 }));
  act(() => result.current.setDraft({ ...result.current.draft, keepCagr: "11.123456789", switchCagr: "-0.25" }));
  await waitFor(() => expect(result.current.status).toBe("ready"));
  expect(transport.runWhatIf.mock.calls[0][0]).toMatchObject({ keep_cagr: "0.11123456789", switch_cagr: "-0.0025" });
  await act(async () => { await result.current.saveJournal(); });
  expect(transport.saveWhatIfNote).toHaveBeenCalledWith({ request: result.current.request, as: "note" });
});

it("clears the previous member's draft and result when the shell scope changes", () => {
  let scope: ScopeValue = { viewMode: "member", memberId: sellStepBeacon.member.id, members: sellStepBeacon.members, scopeKey: "member-one", setMember: vi.fn(), setAggregate: vi.fn(), refreshMembers: vi.fn() };
  const transport = api();
  const { result, rerender } = renderHook(() => useWhatIf({ initial: sellStepBeacon, api: transport }), {
    wrapper: ({ children }) => <ScopeContext.Provider value={scope}>{children}</ScopeContext.Provider>,
  });
  scope = { ...scope, memberId: sellStepBeacon.members[1].id, scopeKey: "member-two" };
  rerender();
  expect(result.current.member?.id).toBe(sellStepBeacon.members[1].id);
  expect(result.current.draft.sells).toEqual([]);
  expect(result.current.response).toBeNull();
});

it("preselects only the entry-point fund and never guesses a sale or return", () => {
  window.history.replaceState(null, "", "/?sell=fund-entry");
  try {
    const { result } = renderHook(() => useWhatIf());
    expect(result.current.draft.sells).toEqual([{ scheme_id: "fund-entry", folio_id: null, by: "amount", value: "" }]);
    expect(result.current.draft.keepCagr).toBe("");
    expect(result.current.request).toBeNull();
  } finally {
    window.history.replaceState(null, "", "/");
  }
});
