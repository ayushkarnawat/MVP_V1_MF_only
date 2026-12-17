import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import consent from "../assets-shared/consent_state.json";
import PropertyDetailRoute from "./PropertyDetailRoute";
import property from "./fixtures/re_property_valuation.json";
import index from "./fixtures/re_index_check.json";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";

vi.mock("../../components/ui/charts/line-area-chart", () => ({ LineAreaChart: () => null }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

function mockApi(data: object = property, accepted = true, failSave = false) {
  return vi.spyOn(client, "cachedFetch").mockImplementation(async (url: string, init?: RequestInit) => {
    if (url.includes("/assets/consent")) return init?.method === "POST"
      ? Response.json({}) : Response.json({ ...consent, accepted });
    if (init?.method === "POST" && failSave) return Response.json({ detail: "failure" }, { status: 422 });
    return Response.json(data);
  });
}
function mount() {
  render(<MemoryRouter initialEntries={["/portfolio/real-estate/properties/" + property.property.id]}>
    <Routes><Route path="/portfolio/real-estate/properties/:id" element={<PropertyDetailRoute />} /></Routes>
  </MemoryRouter>);
}

it("loads the property by route id and appends the exact decimal valuation", async () => {
  const fetcher = mockApi(); mount();
  expect(screen.getByRole("status")).toHaveTextContent(copy.loadingText);
  fireEvent.click(await screen.findByRole("button", { name: "Update value" }));
  fireEvent.change(screen.getByLabelText("Current estimated value *"), { target: { value: "13500000.123456" } });
  fireEvent.click(screen.getByLabelText("Valuation date *"));
  fireEvent.click(screen.getByRole("button", { name: "Next month" }));
  fireEvent.click(screen.getByRole("button", { name: "Next month" }));
  fireEvent.click(screen.getByRole("button", { name: "Next month" }));
  fireEvent.click(screen.getByRole("button", { name: /^10 / }));
  fireEvent.click(screen.getByRole("button", { name: "Save value" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => url.endsWith(property.property.id + "/valuations") && init?.body === JSON.stringify({ value: "13500000.123456", as_of: "2026-12-10", source: "self", note: null }))).toBe(true));
});

it("uses the index estimate and patches fixed mode with decimal strings", async () => {
  const fetcher = mockApi({ ...property, estimate_preview: index.estimate }); mount();
  fireEvent.click(await screen.findByRole("switch"));
  await waitFor(() => expect(fetcher.mock.calls.some(([, init]) => init?.method === "PATCH" && init.body === JSON.stringify({ value_mode: "follow_index" }))).toBe(true));
  fireEvent.click(await screen.findByRole("button", { name: /^Use ₹/ }));
  await waitFor(() => expect(fetcher.mock.calls.some(([, init]) => init?.method === "POST" && init.body === JSON.stringify({ value: index.estimate.value, as_of: index.estimate.as_of, source: "index_estimate_accepted" }))).toBe(true));
});

it("does not load private property data before consent, and posts agreement", async () => {
  let accepted = false;
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async (url: string, init?: RequestInit) => {
    if (url.includes("/assets/consent")) {
      if (init?.method === "POST") { accepted = true; return Response.json({}); }
      return Response.json({ ...consent, accepted });
    }
    return Response.json(property);
  });
  mount();
  fireEvent.click(await screen.findByRole("checkbox"));
  expect(fetcher.mock.calls.every(([url]) => url.includes("/assets/consent"))).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Agree and continue" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([, init]) => init?.method === "POST")).toBe(true));
  expect(await screen.findByRole("button", { name: "Update value" })).toBeInTheDocument();
});

it("uses the latest whole-property valuation rather than the family's value", async () => {
  mockApi({ ...property, property: { ...property.property, share_pct: "50", current_value: "6750000" },
    valuations: [...property.valuations, { ...property.valuations[3], value: "13600000.12" }] });
  mount();
  fireEvent.click(await screen.findByRole("button", { name: "Update value" }));
  expect(screen.getByLabelText("Current estimated value *")).toHaveValue("13600000.12");
});

it("keeps the value sheet open after a failed save", async () => {
  mockApi(property, true, true); mount();
  fireEvent.click(await screen.findByRole("button", { name: "Update value" }));
  fireEvent.click(screen.getByRole("button", { name: "Save value" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(copy.errorText);
  expect(screen.getByRole("button", { name: "Save value" })).toBeInTheDocument();
});

it("keeps unavailable amounts unavailable and allows entering a value", async () => {
  mockApi({ ...property, property: { ...property.property, current_value: null, net_value: null, loans: null, appreciation_pct: null } }); mount();
  expect(await screen.findByText(copy.notAvailable)).toBeInTheDocument();
  expect(screen.queryByTestId("re-valuation-current-value")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Update value" }));
  expect(screen.getByLabelText("Current estimated value *")).toHaveValue("13500000");
});

it("shows fetch errors with a working retry", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async (url: string) => url.includes("/assets/consent")
    ? Response.json({ ...consent, accepted: true }) : Response.json({}, { status: 500 }));
  mount();
  fireEvent.click(await screen.findByRole("button", { name: copy.retry }));
  await waitFor(() => expect(fetcher.mock.calls.filter(([url]) => url.includes("/properties/")).length).toBe(2));
});
