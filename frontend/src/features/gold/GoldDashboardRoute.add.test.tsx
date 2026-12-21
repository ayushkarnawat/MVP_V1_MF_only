import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import type { ComponentProps } from "react";
import type { GoldDashboardPage } from "./GoldDashboardPage";
import GoldDashboardRoute from "./GoldDashboardRoute";
import family from "./fixtures/gold_dashboard_family.json";
vi.mock("../assets-shared/hooks", () => ({ useAssetConsent: () => ({ status: "ready", data: { accepted: true } }) }));
vi.mock("./hooks", () => ({ useGoldDashboard: () => ({ status: "ready", data: family }), useGoldBenchmark: () => ({ status: "loading", data: null }) }));
vi.mock("./GoldDashboardPage", () => ({ GoldDashboardPage: (props: ComponentProps<typeof GoldDashboardPage>) => <button onClick={props.onAddGold}>Add gold</button> }));
function Location() { return <output data-testid="location">{useLocation().pathname}</output>; }
afterEach(cleanup);
it("opens the gold add route from the dashboard add callback", () => {
  render(<MemoryRouter initialEntries={["/portfolio/gold"]}><GoldDashboardRoute /><Location /></MemoryRouter>);
  fireEvent.click(screen.getByRole("button", { name: "Add gold" }));
  expect(screen.getByTestId("location")).toHaveTextContent("/portfolio/gold/add");
});
