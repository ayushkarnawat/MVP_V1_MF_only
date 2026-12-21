import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import consent from "../assets-shared/consent_state.json";
import PropertyDetailRoute from "./PropertyDetailRoute";
import property from "./fixtures/re_property_valuation.json";
import loan from "./fixtures/re_loan.json";
import rent from "./fixtures/re_rent.json";
import rrDelhi from "./fixtures/re_rr_delhi.json";

vi.mock("../../components/ui/charts/line-area-chart", () => ({ LineAreaChart: () => null }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

function mockApi() {
  const body = { ...property, loans: [loan], rent };
  return vi.spyOn(client, "cachedFetch").mockImplementation(async (url: string) => {
    if (url.includes("/assets/consent")) return Response.json({ ...consent, accepted: true });
    if (url.includes("/ready-reckoner")) return Response.json({ ...rrDelhi, rr_source: "delhi_circle_rates",
      category: "A", area_sqm: "85.5" });
    return Response.json(body);
  });
}

it("passes property name, invested cost and RR area into the presentational components", async () => {
  mockApi();
  render(<MemoryRouter initialEntries={["/portfolio/real-estate/properties/" + property.property.id]}>
    <Routes><Route path="/portfolio/real-estate/properties/:id" element={<PropertyDetailRoute />} /></Routes>
  </MemoryRouter>);
  expect(await screen.findByText(/on ₹83(\.00)? L invested/)).toBeInTheDocument();
  expect(await screen.findByDisplayValue("85.5 sq m")).toBeInTheDocument();
  fireEvent.click(await screen.findByRole("button", { name: "Home loan · bank" }));
  expect(await screen.findByText("Home loan · Baner Flat, Pune")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "I know the balance" })).toBeNull();
});
