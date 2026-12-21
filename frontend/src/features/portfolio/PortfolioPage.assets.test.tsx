import { cleanup, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "../../shell/testing";
import { RegistryContext } from "../../shell/registry/RegistryContext";
import { buildRegistry, withAssetFlags } from "../../shell/registry/buildRegistry";
import * as homeApi from "../home/api";
import data from "../home/fixtures/home_allocation_gre.json";
import type { AllocationResponse } from "../home/types";
import PortfolioPage from "./PortfolioPage";
vi.mock("./api", () => ({ getPortfolioSummary: () => new Promise(() => {}), getPortfolioAllocation: () => new Promise(() => {}), getPortfolioValueSeries: () => new Promise(() => {}), getPortfolioInsights: () => new Promise(() => {}) }));
vi.mock("../assets-shared/useFeatureFlag", () => ({ useFeatureFlag: () => true }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
it("loads allocation for the selected member and mounts the live investment class row", async () => {
  const getAllocation = vi.spyOn(homeApi, "getAllocation").mockResolvedValue(data as AllocationResponse);
  renderInShell(<RegistryContext.Provider value={withAssetFlags(buildRegistry(), { gold: true, real_estate: true })}><PortfolioPage /></RegistryContext.Provider>, { scope: { viewMode: "member", memberId: "test-member" } });
  expect(await screen.findByRole("link", { name: "Gold" })).toHaveAttribute("href", "/portfolio/gold");
  expect(getAllocation.mock.calls[0][0]).toEqual({ viewMode: "member", memberId: "test-member" });
});
