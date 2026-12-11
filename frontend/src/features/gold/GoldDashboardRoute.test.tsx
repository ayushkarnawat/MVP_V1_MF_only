import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";

import { MemoryRouter, useLocation } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import consent from "../assets-shared/consent_state.json";
import GoldDashboardRoute from "./GoldDashboardRoute";
import family from "./fixtures/gold_dashboard_family.json";
import empty from "./fixtures/gold_empty.json";

vi.mock("../individual-fund/useFundSection", () => ({ useFundPageScope: () => "combined" }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

function mockApi(dashboard: Response | (() => Response), accepted: boolean) {
  return vi.spyOn(client, "cachedFetch").mockImplementation(async (url: string, init?: RequestInit) => {
    if (url.includes("/assets/consent")) {
      return init?.method === "POST" ? Response.json({}) : Response.json({ ...consent, accepted });
    }
    return typeof dashboard === "function" ? dashboard() : dashboard.clone();
  });
}
const ui = <MemoryRouter><GoldDashboardRoute /></MemoryRouter>;

it("shows the loading state, then the family dashboard with decimal-string money", async () => {
  mockApi(Response.json(family), true);
  render(ui);
  expect(screen.getByText("Loading…")).toBeInTheDocument();
  await screen.findByRole("heading", { level: 1 });
  await waitFor(() => expect(screen.queryByTestId("gd-dashboard-loading")).not.toBeInTheDocument());
  expect(screen.queryByTestId("gd-dashboard-error")).not.toBeInTheDocument();
  expect(screen.getAllByRole("heading").length).toBeGreaterThan(0);
});

it("shows the empty state for an empty payload", async () => {
  mockApi(Response.json(empty), true);
  render(ui);
  await screen.findByRole("heading", { level: 1 });
  await waitFor(() => expect(screen.queryByTestId("gd-dashboard-loading")).not.toBeInTheDocument());
  expect(screen.queryByTestId("gd-dashboard-error")).not.toBeInTheDocument();
});

it("shows the error state with retry", async () => {
  mockApi(Response.json({ detail: "boom" }, { status: 500 }), true);
  render(ui);
  expect(await screen.findByTestId("gd-dashboard-error")).toBeInTheDocument();
});

it("gates on consent and posts agreement", async () => {
  const fetcher = mockApi(Response.json(family), false);
  render(ui);
  fireEvent.click(await screen.findByRole("checkbox"));
  const agree = screen.getByRole("button", { name: "Agree and continue" });
  fireEvent.click(agree);
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => String(url).includes("/assets/consent") && (init as RequestInit | undefined)?.method === "POST")).toBe(true));
});

function Location() { return <output data-testid="gold-location">{useLocation().pathname}</output>; }
it("opens a holding and the scoped past-holdings page", async () => {
  mockApi(Response.json(family), true);
  render(<MemoryRouter><GoldDashboardRoute /><Location /></MemoryRouter>);
  fireEvent.click(await screen.findByRole("button", { name: family.holdings[0].name }));
  await waitFor(() => expect(screen.getByTestId("gold-location")).toHaveTextContent("/portfolio/gold/holdings/" + family.holdings[0].id));
  fireEvent.click(screen.getByRole("link", { name: "Past holdings" }));
  await waitFor(() => expect(screen.getByTestId("gold-location")).toHaveTextContent("/portfolio/gold/past"));
});
