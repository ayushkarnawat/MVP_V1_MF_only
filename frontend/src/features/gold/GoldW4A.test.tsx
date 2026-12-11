import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import consent from "../assets-shared/consent_state.json";
import physical from "./fixtures/gold_holding_physical.json";
import sgb from "./fixtures/gold_holding_sgb.json";
import fund from "./fixtures/gold_holding_fund_link.json";
import stale from "./fixtures/gold_stale.json";
import reminders from "./fixtures/gold_reminders_three.json";
import split from "./fixtures/gold_split_row.json";
import benchmark from "./fixtures/gold_benchmark.json";
import GoldHoldingRoute from "./GoldHoldingRoute";
import GoldDashboardRoute from "./GoldDashboardRoute";

vi.mock("../individual-fund/useFundSection", () => ({ useFundPageScope: () => "combined" }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
function mockApi(detail: unknown, rejectPayment = false) {
  return vi.spyOn(client, "cachedFetch").mockImplementation(async (url: string, init?: RequestInit) => {
    if (url.includes("/assets/consent")) return Response.json({ ...consent, accepted: true });
    if (url.includes("/benchmark")) return Response.json(benchmark);
    if (url.includes("/dashboard")) return Response.json(stale);
    if (url.includes("/splits")) return Response.json(split);
    if (url.includes("/reminders")) return Response.json(reminders);
    if (url.includes("/payment-correction") && rejectPayment) return Response.json({ detail: "Corrected payment cannot be lower" }, { status: 422 });
    return Response.json(detail);
  });
}
function Location() { return <output data-testid="location">{useLocation().pathname}</output>; }
function mount(id: string) {
  render(<MemoryRouter initialEntries={["/portfolio/gold/holdings/" + id]}><Routes>
    <Route path="/portfolio/gold/holdings/:id" element={<GoldHoldingRoute />} />
    <Route path="/explore/funds/:id" element={<Location />} />
  </Routes></MemoryRouter>);
}
function posted(fetcher: ReturnType<typeof mockApi>, suffix: string, body: object) {
  return fetcher.mock.calls.some(([url, init]) => String(url).endsWith(suffix) && init?.method === "POST" && init.body === JSON.stringify(body));
}
it.each([ ["Override price", "manual_override"], ["Add a jeweller quote", "jeweller_quote"] ])("sends %s as an exact total holding value", async (button, source) => {
  const fetcher = mockApi(physical); mount(physical.holding.id);
  fireEvent.click(await screen.findByRole("button", { name: button }));
  const sheet = within(screen.getByRole("dialog"));
  fireEvent.change(sheet.getByLabelText(/Price per gram/), { target: { value: "15200.01" } });
  fireEvent.change(sheet.getByLabelText(/As on/), { target: { value: "2026-09-30" } });
  fireEvent.click(sheet.getByRole("button", { name: "Save override" }));
  await waitFor(() => expect(posted(fetcher, "/price-override", { source, value: "835392.5496", as_of: "2026-09-30", note: "" })).toBe(true));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
});
it("opts into early exit reminders", async () => {
  const fetcher = mockApi(sgb); mount(sgb.holding.id);
  fireEvent.click(await screen.findByRole("button", { name: "Remind me" }));
  await waitFor(() => expect(posted(fetcher, "/reminders", { kind: "sgb_early_exit_opt_in", held: true })).toBe(true));
});
it.each([ ["Yes", true], ["No", false] ])("posts the %s redemption answer", async (label, held) => {
  const fetcher = mockApi({ ...sgb, maturity_date: "2026-09-01" }); mount(sgb.holding.id);
  fireEvent.click(await screen.findByRole("button", { name: label, exact: true }));
  await waitFor(() => expect(posted(fetcher, "/reminders", { kind: "redemption_asked", held })).toBe(true));
});
it("shows the backend payment correction error and retains the form", async () => {
  const fetcher = mockApi(sgb, true); mount(sgb.holding.id);
  fireEvent.click(await screen.findByRole("button", { name: "Correct a payment" }));
  const sheet = within(screen.getByRole("dialog"));
  fireEvent.change(sheet.getByLabelText("Amount"), { target: { value: "1" } });
  fireEvent.change(sheet.getByLabelText(/As on/), { target: { value: "2026-09-01" } });
  fireEvent.click(sheet.getByRole("button", { name: "Save" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Corrected payment cannot be lower");
  expect(posted(fetcher, "/payment-correction", { amount_paid: "1", as_of: "2026-09-01" })).toBe(true);
  expect(screen.getByRole("dialog")).toBeInTheDocument();
});
it("opens the fund by scheme id and renders read-only splits", async () => {
  const schemeId = "00000000-0000-0000-0000-000000000999";
  const fetcher = mockApi({ ...fund, scheme_id: schemeId, holding: { ...fund.holding, gold_type: "etf", scheme_id: schemeId } });
  mount(fund.holding.id);
  expect(await screen.findByTestId("gd-split-banner")).toHaveTextContent(split.banner);
  expect(screen.queryByRole("button", { name: /confirm/i })).not.toBeInTheDocument();
  expect(fetcher.mock.calls.some(([, init]) => init?.method === "POST")).toBe(false);
  fireEvent.click(screen.getByRole("button", { name: "View in Mutual Funds" }));
  expect(await screen.findByTestId("location")).toHaveTextContent("/explore/funds/" + schemeId);
});
it("loads scoped benchmark cards and mounts the dashboard price source sheet", async () => {
  const fetcher = mockApi(sgb);
  render(<MemoryRouter><GoldDashboardRoute /></MemoryRouter>);
  expect(await screen.findByTestId("gd-benchmark-1Y")).toBeInTheDocument();
  expect(screen.getByTestId("gd-benchmark-same-money-xirr")).toBeInTheDocument();
  expect(fetcher.mock.calls.some(([url]) => String(url).endsWith("/gold/benchmark?scope=combined"))).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Unifolio gold rate (999)" }));
  expect(screen.getByRole("dialog", { name: "Unifolio gold rate · 999" })).toBeInTheDocument();
});
it("preserves nullable same-money XIRR without inventing zero", async () => {
  const fetcher = mockApi(sgb);
  const original = fetcher.getMockImplementation()!;
  fetcher.mockImplementation(async (url: string, init?: RequestInit) => url.includes("/benchmark") ? Response.json({ ...benchmark, same_money: { ...benchmark.same_money, xirr: null } }) : original(url, init));
  render(<MemoryRouter><GoldDashboardRoute /></MemoryRouter>);
  await screen.findByTestId("gd-benchmark-1Y");
  expect(screen.queryByTestId("gd-benchmark-same-money-xirr")).not.toBeInTheDocument();
});

it("saves a payment correction and reloads the holding", async () => {
  const fetcher = mockApi(sgb); mount(sgb.holding.id);
  fireEvent.click(await screen.findByRole("button", { name: "Correct a payment" }));
  const sheet = within(screen.getByRole("dialog"));
  fireEvent.change(sheet.getByLabelText("Amount"), { target: { value: "999999.01" } });
  fireEvent.change(sheet.getByLabelText(/As on/), { target: { value: "2026-09-01" } });
  fireEvent.click(sheet.getByRole("button", { name: "Save" }));
  await waitFor(() => expect(posted(fetcher, "/payment-correction", { amount_paid: "999999.01", as_of: "2026-09-01" })).toBe(true));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  await screen.findByRole("heading", { name: sgb.holding.name });
  expect(fetcher.mock.calls.filter(([url, init]) => String(url).endsWith("/gold/holdings/" + sgb.holding.id) && init?.method !== "POST").length).toBeGreaterThan(1);
});
it("keeps the override sheet open on a rejected value", async () => {
  const fetcher = mockApi(physical);
  const original = fetcher.getMockImplementation()!;
  fetcher.mockImplementation(async (url: string, init?: RequestInit) => url.endsWith("/price-override") ? Response.json({ detail: "Invalid quote date" }, { status: 422 }) : original(url, init));
  mount(physical.holding.id);
  fireEvent.click(await screen.findByRole("button", { name: "Add a jeweller quote" }));
  const sheet = within(screen.getByRole("dialog"));
  fireEvent.change(sheet.getByLabelText(/Price per gram/), { target: { value: "15200.01" } });
  fireEvent.change(sheet.getByLabelText(/As on/), { target: { value: "2026-09-30" } });
  fireEvent.click(sheet.getByRole("button", { name: "Save override" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Invalid quote date");
  expect(screen.getByRole("dialog")).toBeInTheDocument();
});
