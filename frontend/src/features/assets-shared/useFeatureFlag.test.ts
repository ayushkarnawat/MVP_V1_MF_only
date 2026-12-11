import { renderHook } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { useFeatureFlag } from "./useFeatureFlag";

const auth = vi.hoisted(() => ({ me: null as { flags?: Record<string, boolean> } | null }));
vi.mock("../auth/AuthContext", () => ({ useAuth: () => auth, useOptionalAuth: () => auth }));

it("defaults off and follows auth flag changes", () => {
  const { result, rerender } = renderHook(() => useFeatureFlag("gold"));
  expect(result.current).toBe(false);
  auth.me = { flags: { gold: true } };
  rerender();
  expect(result.current).toBe(true);
  auth.me = { flags: { gold: false } };
  rerender();
  expect(result.current).toBe(false);
  auth.me = null;
  rerender();
  expect(result.current).toBe(false);
});
