import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { fxEquityDefault, fxMemberPriya } from "./fixtures/xrayFixtures";
import { useFundXray } from "./useFundXray";

const mocks = vi.hoisted(() => ({ getFundXray: vi.fn(), scope: { viewMode: "aggregate" as "aggregate" | "member", memberId: null as string | null, userId: "invented-user" } }));
vi.mock("../api", () => ({ getFundXray: mocks.getFundXray }));
vi.mock("../../../shell/scope/ScopeContext", () => ({ useScope: () => mocks.scope }));

beforeEach(() => {
  mocks.getFundXray.mockReset();
  mocks.scope = { viewMode: "aggregate", memberId: null, userId: "invented-user" };
});

it("loads aggregate, clears data on scope change and aborts the old request", async () => {
  mocks.getFundXray.mockResolvedValueOnce(fxEquityDefault);
  const { result, rerender, unmount } = renderHook(useFundXray);
  expect(result.current.status).toBe("loading");
  await waitFor(() => expect(result.current.data).toBe(fxEquityDefault));
  expect(mocks.getFundXray.mock.calls[0][0]).toEqual({ viewMode: "aggregate", memberId: null });
  const oldSignal = mocks.getFundXray.mock.calls[0][1] as AbortSignal;
  let finish: (value: typeof fxMemberPriya) => void = () => {};
  mocks.getFundXray.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; }));
  mocks.scope = { ...mocks.scope, viewMode: "member", memberId: "priya" };
  rerender();
  expect(result.current).toMatchObject({ status: "loading", data: null });
  expect(oldSignal.aborted).toBe(true);
  expect(mocks.getFundXray.mock.calls[1][0]).toEqual({ viewMode: "member", memberId: "priya" });
  await act(async () => { finish(fxMemberPriya); });
  expect(result.current.data).toBe(fxMemberPriya);
  const signal = mocks.getFundXray.mock.calls[1][1] as AbortSignal;
  unmount();
  expect(signal.aborted).toBe(true);
});

it("exposes an error and retries the same scope", async () => {
  mocks.getFundXray.mockRejectedValueOnce(new Error("unavailable")).mockResolvedValueOnce(fxEquityDefault);
  const { result } = renderHook(useFundXray);
  await waitFor(() => expect(result.current.status).toBe("error"));
  expect(result.current.data).toBeNull();
  act(() => result.current.retry());
  await waitFor(() => expect(result.current.data).toBe(fxEquityDefault));
  expect(mocks.getFundXray).toHaveBeenCalledTimes(2);
});

it("ignores late results and refetches when the signed-in user changes", async () => {
  let finish: (value: typeof fxEquityDefault) => void = () => {};
  mocks.getFundXray.mockImplementationOnce(() => new Promise(resolve => { finish = resolve; })).mockResolvedValue(fxMemberPriya);
  const { result, rerender } = renderHook(useFundXray);
  mocks.scope = { ...mocks.scope, viewMode: "member", memberId: "priya" };
  rerender();
  await waitFor(() => expect(result.current.data).toBe(fxMemberPriya));
  await act(async () => { finish(fxEquityDefault); });
  expect(result.current.data).toBe(fxMemberPriya);
  mocks.scope = { ...mocks.scope, userId: "another-invented-user" };
  rerender();
  await waitFor(() => expect(mocks.getFundXray).toHaveBeenCalledTimes(3));
});
