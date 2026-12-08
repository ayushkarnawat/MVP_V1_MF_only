import { renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { expect, it } from "vitest";
import { ScopeContext } from "@/shell/scope/ScopeContext";
import type { ScopeValue } from "@/shell/scope/scopeTypes";
import { useExploreScope, withScope } from "./useExploreScope";

function wrapper(value: Partial<ScopeValue>) {
  return ({ children }: { children: ReactNode }) => <ScopeContext.Provider value={value as ScopeValue}>{children}</ScopeContext.Provider>;
}
it("is family without a provider and in family view", () => {
  expect(renderHook(() => useExploreScope()).result.current).toBe("family");
  expect(renderHook(() => useExploreScope(), { wrapper: wrapper({ viewMode: "aggregate", memberId: null }) }).result.current).toBe("family");
});
it("is the member id in member view", () => {
  expect(renderHook(() => useExploreScope(), { wrapper: wrapper({ viewMode: "member", memberId: "m-1" }) }).result.current).toBe("m-1");
});
it("adds scope only for a member and keeps the family URL unchanged", () => {
  expect(withScope("/explore/categories", "family")).toBe("/explore/categories");
  expect(withScope("/explore/categories", "m-1")).toBe("/explore/categories?scope=m-1");
  expect(withScope("/explore/x?plan=direct", "m 1")).toBe("/explore/x?plan=direct&scope=m%201");
});
