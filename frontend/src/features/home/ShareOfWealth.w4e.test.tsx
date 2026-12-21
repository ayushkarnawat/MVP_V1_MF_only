import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import allocationFixture from "./fixtures/home_allocation_gre.json";
import legacyFixture from "./fixtures/allocation_fallback.json";
import { ShareOfWealth } from "./ShareOfWealth";

import type { AllocationPayload } from "./allocationMapping";

const allocation = allocationFixture as AllocationPayload;
const legacy = legacyFixture as AllocationPayload;
afterEach(cleanup);
it("maps the property tile to its net share and leaves the gross payload unchanged", () => {
  const data = { ...allocation, tracked_wealth: "1000.00", by_source: { real_estate: { manual: "500.00" } },
    classes: allocation.classes.map(row => row.key === "real_estate" ? { ...row, value: "750.00", percentage: "75.00" } : row) };
  render(<ShareOfWealth data={data} />);
  const tile = screen.getByText("Real estate (net of loans)").closest('[role="listitem"]')!;
  expect(within(tile as HTMLElement).getByText("50.0%")).toBeInTheDocument();
  expect(data.classes.find(row => row.key === "real_estate")?.value).toBe("750.00");
});
it("accepts omitted module fields on a legacy response without inventing tracked wealth", () => {
  render(<ShareOfWealth data={legacy} />);
  expect(screen.queryByRole("list")).not.toBeInTheDocument();
});
it("defaults optional metadata when tracked wealth is supplied", () => {
  render(<ShareOfWealth data={{ ...legacy, tracked_wealth: "1000.00" }} />);
  expect(screen.getByRole("list")).toBeInTheDocument();
  expect(screen.queryByText("Real Estate", { exact: true })).not.toBeInTheDocument();
  expect(screen.queryByRole("note")).not.toBeInTheDocument();
});
it("never labels gross property exposure as net when net sources are missing or need summing", () => {
  const { rerender } = render(<ShareOfWealth data={{ ...allocation, by_source: {} }} />);
  expect(screen.queryByText("Real Estate", { exact: true })).not.toBeInTheDocument();
  rerender(<ShareOfWealth data={{ ...allocation, by_source: { real_estate: { manual: "100.00", mutual_funds: "200.00" } } }} />);
  expect(screen.queryByText("Real Estate", { exact: true })).not.toBeInTheDocument();
});
