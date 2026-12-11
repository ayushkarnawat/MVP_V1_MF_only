import { cleanup, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "../../shell/testing";
import { buildRegistry, withAssetFlags } from "../../shell/registry/buildRegistry";
import * as homeApi from "../home/api";
import fixture from "../home/fixtures/home_allocation_gre.json";
import type { AllocationPayload } from "../home/allocationMapping";
import PortfolioPage from "./PortfolioPage";

vi.mock("./api", () => ({ getPortfolioSummary: () => new Promise(() => {}), getPortfolioAllocation: () => new Promise(() => {}), getPortfolioValueSeries: () => new Promise(() => {}), getPortfolioInsights: () => new Promise(() => {}) }));
vi.mock("../assets-shared/useFeatureFlag", () => ({ useFeatureFlag: () => true }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
it("loads net property and gold rows from the same scoped Home allocation at /portfolio", async () => {
  const allocation = fixture as AllocationPayload;
  const data = { ...allocation, tracked_wealth: "1000.00", by_source: { real_estate: { manual: "500.00" } },
    classes: allocation.classes.map(row => row.key === "real_estate" ? { ...row, value: "750.00", percentage: "75.00" } : row) };
  const getAllocation = vi.spyOn(homeApi, "getAllocation").mockResolvedValue(data);
  renderInShell(<PortfolioPage />, { path: "/portfolio", routes: withAssetFlags(buildRegistry(), { gold: true, real_estate: true }),
    scope: { viewMode: "member", memberId: "test-member" } });
  const property = (await screen.findByRole("link", { name: "Real Estate" })).closest("tr")!;
  expect(within(property).getByText("₹500")).toBeInTheDocument();
  expect(within(property).getByText("50.0%")).toBeInTheDocument();
  expect(await screen.findByRole("link", { name: "Gold" })).toHaveAttribute("href", "/portfolio/gold");
  expect(getAllocation).toHaveBeenCalledTimes(1);
  expect(getAllocation.mock.calls[0][0]).toEqual({ viewMode: "member", memberId: "test-member" });
});
