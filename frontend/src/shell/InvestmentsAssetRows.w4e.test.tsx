import { cleanup, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it } from "vitest";
import allocationFixture from "../features/home/fixtures/home_allocation_gre.json";
import { InvestmentsAssetRows } from "./InvestmentsAssetRows";
import { Sidebar } from "./layout/Sidebar";
import { buildRegistry, withAssetFlags } from "./registry/buildRegistry";
import { RegistryContext } from "./registry/RegistryContext";

import type { AllocationPayload } from "../features/home/allocationMapping";

const allocation = allocationFixture as AllocationPayload;
const data = { ...allocation, tracked_wealth: "1000.00", by_source: { real_estate: { manual: "500.00" } },
  classes: allocation.classes.map(row => row.key === "real_estate" ? { ...row, value: "750.00", percentage: "75.00" } : row) };
afterEach(cleanup);
it.each([{ gold: false, real_estate: false }, { gold: true, real_estate: false },
  { gold: false, real_estate: true }, { gold: true, real_estate: true }])("shares flag state with the sidebar: %j", flags => {
  render(<MemoryRouter><RegistryContext.Provider value={withAssetFlags(buildRegistry(), flags)}>
    <Sidebar pathname="/portfolio" /><InvestmentsAssetRows data={data} />
  </RegistryContext.Provider></MemoryRouter>);
  if (!flags.gold && !flags.real_estate) { expect(screen.queryByRole("table")).not.toBeInTheDocument(); return; }
  const table = within(screen.getByRole("table"));
  for (const [label, enabled] of [["Gold", flags.gold], ["Real Estate", flags.real_estate]] as const) {
    if (!enabled) { expect(table.queryByText(label, { exact: true })).not.toBeInTheDocument(); expect(table.queryByText("Soon")).not.toBeInTheDocument(); continue; }
    const row = table.getByText(label, { exact: true }).closest("tr")!;
    expect(within(row).queryByRole("link", { name: label }) !== null).toBe(enabled);
    if (enabled && label === "Real Estate") {
      expect(within(row).getByText("net of loans")).toBeInTheDocument();
      expect(within(row).getByText("₹500")).toBeInTheDocument();
      expect(within(row).getByText("50.0%")).toBeInTheDocument();
      expect(within(row).queryByText("₹750")).not.toBeInTheDocument();
    }
  }
});
