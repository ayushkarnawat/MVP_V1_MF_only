import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import consent from "../assets-shared/consent_state.json";
import sgb from "./fixtures/gold_holding_sgb.json";
import physical from "./fixtures/gold_holding_physical.json";
import fund from "./fixtures/gold_holding_fund_link.json";
import stale from "./fixtures/gold_stale.json";
import reminders from "./fixtures/gold_reminders_three.json";
import past from "./fixtures/gold_past.json";
import GoldHoldingRoute, { GoldPastRoute } from "./GoldHoldingRoute";

vi.mock("../individual-fund/useFundSection", () => ({ useFundPageScope: () => "combined" }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
function mockApi(detail: unknown = sgb, accepted = true) {
  let current = detail;
  return vi.spyOn(client, "cachedFetch").mockImplementation(async (url: string, init?: RequestInit) => {
    if (url.includes("/assets/consent")) return Response.json({ ...consent, accepted });
    if (url.includes("/gold/dashboard")) return Response.json(stale);
    if (url.includes("/reminders")) return Response.json(reminders);
    if (url.includes("/gold/past")) return Response.json(past);
    if (init?.method === "PATCH") current = { ...physical, pledged: true };
    return Response.json(current);
  });
}
function Location() { return <output data-testid="location">{useLocation().pathname}</output>; }
function mount(id = sgb.holding.id) {
  return render(<MemoryRouter initialEntries={["/portfolio/gold/holdings/" + id]}><Routes>
    <Route path="/portfolio/gold/holdings/:id" element={<GoldHoldingRoute />} />
    <Route path="/portfolio" element={<h1>Investments</h1>} />
  </Routes><Location /></MemoryRouter>);
}
it("loads the holding and reminders and opens the price-source sheet", async () => {
  mockApi(); mount();
  expect(await screen.findByRole("heading", { name: sgb.holding.name })).toBeInTheDocument();
  expect(await screen.findByText(reminders.reminders[0].message)).toBeInTheDocument();
  fireEvent.click(await screen.findByRole("button", { name: "Unifolio gold rate (999)" }));
  expect(screen.getByRole("dialog", { name: "Unifolio gold rate · 999" })).toBeInTheDocument();
});
it("gates reads behind consent and cancels to Portfolio", async () => {
  const fetcher = mockApi(sgb, false); mount();
  await screen.findByRole("checkbox");
  expect(fetcher.mock.calls.every(([url]) => String(url).includes("/assets/consent"))).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Not now" }));
  expect(await screen.findByRole("heading", { name: "Investments" })).toBeInTheDocument();
});
it("agrees then loads the holding", async () => {
  let accepted = false;
  const fetcher = mockApi();
  const original = fetcher.getMockImplementation()!;
  fetcher.mockImplementation(async (url: string, init?: RequestInit) => {
    if (url.includes("/assets/consent")) {
      if (init?.method === "POST") accepted = true;
      return Response.json({ ...consent, accepted });
    }
    return original(url, init);
  });
  mount(); fireEvent.click(await screen.findByRole("checkbox"));
  fireEvent.click(screen.getByRole("button", { name: "Agree and continue" }));
  expect(await screen.findByRole("heading", { name: sgb.holding.name })).toBeInTheDocument();
});
it("patches the pledge and refreshes the detail", async () => {
  const fetcher = mockApi(physical); mount(physical.holding.id);
  fireEvent.click(await screen.findByRole("switch", { name: "Pledged" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => String(url).endsWith("/gold/holdings/" + physical.holding.id) && init?.method === "PATCH" && init.body === JSON.stringify({ pledged: true }))).toBe(true));
  await waitFor(() => expect(screen.getByRole("switch", { name: "Pledged" })).toBeChecked());
});
it("keeps the per-gram override out of the total-value endpoint", async () => {
  const fetcher = mockApi(physical); mount(physical.holding.id);
  fireEvent.click(await screen.findByRole("button", { name: "Override price" }));
  const sheet = within(screen.getByRole("dialog", { name: "Override price · " + physical.holding.name }));
  fireEvent.change(sheet.getByLabelText(/Price per gram/), { target: { value: "15200.01" } });
  fireEvent.click(sheet.getByLabelText(/As on/));
  fireEvent.click(within(sheet.getByRole("dialog", { name: "Choose date" })).getByRole("button", { name: /^15 / }));
  fireEvent.click(sheet.getByRole("button", { name: "Save override" }));
  // Updated: a later round wired the sheet, so it now posts the total value to the price-override endpoint (exact body is covered in GoldW4A.test.tsx).
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => String(url).endsWith("/price-override") && init?.method === "POST")).toBe(true));
});
it("renders fund detail without treating an asset id as a scheme id", async () => {
  const fetcher = mockApi(fund); mount(fund.holding.id);
  fireEvent.click(await screen.findByRole("button", { name: "View in Mutual Funds" }));
  expect(screen.getByTestId("location")).toHaveTextContent("/portfolio/gold/holdings/" + fund.holding.id);
  expect(fetcher.mock.calls.some(([, init]) => init?.method === "POST")).toBe(false);
});
it("shows a retryable holding error", async () => {
  const fetcher = mockApi();
  const original = fetcher.getMockImplementation()!;
  let failed = true;
  fetcher.mockImplementation(async (url: string, init?: RequestInit) => url.includes("/holdings/") && !url.includes("/reminders") && failed ? Response.json({}, { status: 500 }) : original(url, init));
  mount(); await screen.findByRole("alert"); failed = false;
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByRole("heading", { name: sgb.holding.name })).toBeInTheDocument();
});
it("renders physical unavailability without inventing a rate", async () => {
  const fetcher = mockApi({ ...physical, holding: { ...physical.holding, value: null, gain: null, xirr: null, status: "unavailable" } });
  const original = fetcher.getMockImplementation()!;
  fetcher.mockImplementation(async (url: string, init?: RequestInit) => url.includes("/gold/dashboard") ? Response.json({ ...stale, price: null }) : original(url, init));
  mount(physical.holding.id);
  expect(await screen.findByText("Price unavailable. Add your jeweller's quote.")).toBeInTheDocument();
  expect(screen.queryByTestId("gd-physical-calculation")).not.toBeInTheDocument();
});
it("loads past holdings through the scoped hook", async () => {
  const fetcher = mockApi();
  render(<MemoryRouter><GoldPastRoute /></MemoryRouter>);
  expect(await screen.findByRole("table", { name: "Past holdings" })).toBeInTheDocument();
  expect(fetcher.mock.calls.some(([url]) => String(url).endsWith("/gold/past?scope=combined"))).toBe(true);
});

it("shows pledge failures without changing the displayed pledge", async () => {
  const fetcher = mockApi(physical);
  const original = fetcher.getMockImplementation()!;
  fetcher.mockImplementation(async (url: string, init?: RequestInit) => init?.method === "PATCH" ? Response.json({}, { status: 422 }) : original(url, init));
  mount(physical.holding.id);
  fireEvent.click(await screen.findByRole("switch", { name: "Pledged" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(/422/);
  expect(screen.getByRole("switch", { name: "Pledged" })).not.toBeChecked();
});
it("renders an ETF through the fund card without guessing its scheme", async () => {
  mockApi({ ...fund, holding: { ...fund.holding, gold_type: "etf" } });
  mount(fund.holding.id);
  expect(await screen.findByRole("button", { name: "View in Mutual Funds" })).toBeInTheDocument();
});
it("does not post to missing reminder or payment endpoints", async () => {
  const fetcher = mockApi(); mount();
  fireEvent.click(await screen.findByRole("button", { name: "Correct a payment" }));
  // Updated: opening the payment form posts nothing until it is filled in; Remind me now posts a reminder (exact bodies are covered in GoldW4A.test.tsx).
  expect(fetcher.mock.calls.some(([url, init]) => String(url).endsWith("/payment-correction") && init?.method === "POST")).toBe(false);
  fireEvent.click(await screen.findByRole("button", { name: "Remind me" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => String(url).endsWith("/reminders") && init?.method === "POST")).toBe(true));
});
it("renders an empty past response as a sentence without fabricating rows", async () => {
  const fetcher = mockApi();
  const original = fetcher.getMockImplementation()!;
  fetcher.mockImplementation(async (url: string, init?: RequestInit) => url.includes("/gold/past") ? Response.json({ ...past, holdings: [] }) : original(url, init));
  render(<MemoryRouter><GoldPastRoute /></MemoryRouter>);
  expect(await screen.findByText("No past holdings yet.")).toBeInTheDocument();
  expect(screen.queryByRole("table", { name: "Past holdings" })).not.toBeInTheDocument();
});
it.each([
  ["7000.123", "384726.76"],
  ["₹ 7,000", "384720.00"],
])("sends a 2-decimal total for a typed price of %s", async (typed, expected) => {
  const fetcher = mockApi(physical); mount(physical.holding.id);
  fireEvent.click(await screen.findByRole("button", { name: "Override price" }));
  const sheet = within(screen.getByRole("dialog", { name: "Override price · " + physical.holding.name }));
  fireEvent.change(sheet.getByLabelText(/Price per gram/), { target: { value: typed } });
  fireEvent.click(sheet.getByLabelText(/As on/));
  fireEvent.click(within(sheet.getByRole("dialog", { name: "Choose date" })).getByRole("button", { name: /^15 / }));
  fireEvent.click(sheet.getByRole("button", { name: "Save override" }));
  await waitFor(() => {
    const call = fetcher.mock.calls.find(([url, init]) => String(url).endsWith("/price-override") && init?.method === "POST");
    expect(call).toBeTruthy();
    expect(JSON.parse(String(call![1]!.body)).value).toBe(expected);
  });
});

it("GoldHoldingRoute_date_field_opens_calendar_and_blocks_typing", async () => {
  const fetcher = mockApi(sgb);
  mount();
  fireEvent.click(await screen.findByRole("button", { name: "Correct a payment" }));
  const dialog = screen.getByRole("dialog");
  expect(dialog.querySelector('input[type="date"]')).toBeNull();
  const dateInput = within(dialog).getByTestId("qf-date-input");
  fireEvent.change(dateInput, { target: { value: "2026-01-01" } });
  expect(dateInput).toHaveValue("");

  fireEvent.change(within(dialog).getByLabelText(/Amount/i), { target: { value: "500" } });
  fireEvent.click(dateInput);
  const cal = screen.getByRole("dialog", { name: "Choose date" });
  fireEvent.click(within(cal).getByRole("button", { name: /^15 / }));
  fireEvent.click(within(dialog).getByRole("button", { name: "Save" }));
  await waitFor(() =>
    expect(fetcher.mock.calls.some(([url, init]) => String(url).endsWith("/payment-correction") && init?.method === "POST")).toBe(true),
  );
});
