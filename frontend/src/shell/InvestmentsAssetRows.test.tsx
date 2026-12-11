import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it } from "vitest";
import data from "../features/home/fixtures/home_allocation_gre.json";
import type { AllocationResponse } from "../features/home/types";
import { InvestmentsAssetRows } from "./InvestmentsAssetRows";
import { buildRegistry, withAssetFlags } from "./registry/buildRegistry";
import { RegistryContext } from "./registry/RegistryContext";
const allocation = data as AllocationResponse;
afterEach(cleanup);
it.each([false, true])("uses the same live state as the sidebar (gold=%s)", gold => {
  render(<MemoryRouter><RegistryContext.Provider value={withAssetFlags(buildRegistry(), { gold, real_estate: true })}><InvestmentsAssetRows data={allocation} /></RegistryContext.Provider></MemoryRouter>);
  expect(screen.queryByRole("link", { name: "Gold" }) !== null).toBe(gold);
  expect(screen.queryByRole("link", { name: "Real Estate" })).not.toBeInTheDocument();
  if (gold) { expect(screen.getByText("₹1,010")).toBeInTheDocument(); expect(screen.getByText("19.4%")).toBeInTheDocument(); }
});
it("keeps null values out rather than showing zero", () => {
  render(<MemoryRouter><InvestmentsAssetRows data={{ ...allocation, classes: allocation.classes.map(row => ({ ...row, value: null })) }} /></MemoryRouter>);
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
});
