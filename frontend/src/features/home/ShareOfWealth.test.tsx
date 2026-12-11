import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import data from "./fixtures/home_allocation_gre.json";
import type { AllocationGre } from "./components/ShareOfWealthTiles.props";
import { ShareOfWealth } from "./ShareOfWealth";
const allocation = data as AllocationGre;
afterEach(cleanup);
it("mounts the S5 tiles from the allocation decimal strings", () => {
  render(<ShareOfWealth data={allocation} />);
  expect(screen.getByText("19.4%")).toBeInTheDocument();
  expect(screen.getByText("includes 1 rough entry")).toBeInTheDocument();
});
it("does not invent tracked wealth when the API omits it", () => {
  render(<ShareOfWealth data={{ ...allocation, tracked_wealth: null }} />);
  expect(screen.queryByRole("list")).not.toBeInTheDocument();
});
