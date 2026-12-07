import { renderHook } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { useExploreSection } from "./useExploreSection";
import { useHomePortfolio } from "./useHomePortfolio";

vi.mock("./useExploreSection", () => ({ useExploreSection: vi.fn() }));

it("uses the existing section hook and changes its path with scope", () => {
  const { rerender } = renderHook(({ scope }) => useHomePortfolio(scope), { initialProps: { scope: "family" } });
  expect(useExploreSection).toHaveBeenLastCalledWith("/explore/home/portfolio?scope=family");
  rerender({ scope: "member & one" });
  expect(useExploreSection).toHaveBeenLastCalledWith("/explore/home/portfolio?scope=member+%26+one");
});
