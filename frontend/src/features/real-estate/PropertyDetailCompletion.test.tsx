import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { pickDate } from "@/test/pickDate";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import consent from "../assets-shared/consent_state.json";
import PropertyDetailRoute from "./PropertyDetailRoute";
import property from "./fixtures/re_property_valuation.json";
import loanFixture from "./fixtures/re_loan.json";
import rent from "./fixtures/re_rent.json";
import rrFixture from "./fixtures/re_rr_delhi.json";
import reminders from "./fixtures/re_reminders.json";
import { istToday } from "../../lib/homeToday";

vi.mock("../../components/ui/charts/line-area-chart", () => ({ LineAreaChart: () => null }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
const loan = { ...loanFixture, id: "loan-1" };
const owners = [{ member_id: "member-1", name: "Demo", relation: null, share_pct: "100" }];
function mount(options: { nulls?: boolean; delhi?: boolean; fail?: boolean } = {}) {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async (url: string, init?: RequestInit) => {
    if (url.includes("/assets/consent")) return Response.json({ ...consent, accepted: true });
    if (url.endsWith("/loans/solve")) return options.fail ? Response.json({ detail: "failure" }, { status: 422 }) : Response.json({ amount: "5000000.25", emi: "42000.125", rate: "8.125", months: 240 });
    if (init?.method === "DELETE") return new Response(null, { status: 204 });
    if (init?.method && init.method !== "GET") return options.fail
      ? Response.json({ detail: "failure" }, { status: 422 }) : Response.json({ ...loan });
    if (url.endsWith("/reminder-settings")) return Response.json({ ...reminders, kinds: [], family_weekly_cap: 1 });
    if (url.endsWith("/reminders")) return Response.json({ ...reminders, reminders: [] });
    if (url.includes("/ready-reckoner")) return Response.json({ ...rrFixture,
      rr_source: options.delhi ? "delhi_circle_rates" : "typed", value: rrFixture.reference_value,
      difference_percent: rrFixture.difference_pct });
    return Response.json({ ...property, loans: options.nulls ? [{ ...loan, outstanding: null }] : [loan],
      owners, rent: options.nulls ? { ...rent, net_yield: null } : rent });
  });
  render(<MemoryRouter initialEntries={["/properties/" + property.property.id]}><Routes>
    <Route path="/properties/:id" element={<PropertyDetailRoute />} />
  </Routes></MemoryRouter>);
  return fetcher;
}
it("maps response loans, rent, owners and platform reminder settings", async () => {
  mount();
  expect(await screen.findByTestId("re-loan-outstanding")).toBeInTheDocument();
  expect(screen.getByTestId("re-rent-net-income")).toBeInTheDocument();
  expect(screen.getByLabelText("Share of Demo")).toHaveValue("100");
  expect(await screen.findByText(reminders.family_limit)).toBeInTheDocument();
});
it("saves decimal ownership and the estimated loan balance", async () => {
  const fetcher = mount();
  fireEvent.click(await screen.findByRole("button", { name: "Save" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([, init]) => init?.body === JSON.stringify({ owners: [{ member_id: "member-1", share_pct: "100" }] }))).toBe(true));
  await waitFor(() => expect(screen.getByRole("button", { name: /^Use estimated/ })).toBeEnabled());
  fireEvent.click(screen.getByRole("button", { name: /^Use estimated/ }));
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => url.endsWith("/loan/loan-1") && init?.method === "PATCH" && JSON.parse(String(init.body)).outstanding === loan.outstanding)).toBe(true));
});
it("checks rent using today's IST date and submits changed decimal rent", async () => {
  const fetcher = mount();
  fireEvent.click(await screen.findByRole("button", { name: "Yes" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([, init]) => init?.body === JSON.stringify({ action: "same", from_date: istToday() }))).toBe(true));
  await waitFor(() => expect(screen.getByRole("button", { name: "It changed" })).toBeEnabled());
  fireEvent.click(screen.getByRole("button", { name: "It changed" }));
  fireEvent.change(screen.getByLabelText("Monthly rent *"), { target: { value: "45000.123456" } });
  fireEvent.click(within(screen.getByLabelText("Monthly rent *").closest("form")!).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([, init]) => init?.body === JSON.stringify({ action: "changed", from_date: istToday(), amount: "45000.123456" }))).toBe(true));
});
it("uses typed RR value without adding numbers in the client", async () => {
  const fetcher = mount();
  fireEvent.click(await screen.findByRole("button", { name: "Use RR as current value" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => url.endsWith("/ready-reckoner/use") && init?.body === JSON.stringify({ value: rrFixture.reference_value, on: istToday() }))).toBe(true));
});
it("maps signed-off Delhi rates without an illustrative badge and loads selected category", async () => {
  const fetcher = mount({ delhi: true });
  const category = await screen.findByLabelText("Colony category *");
  expect(screen.queryByText("illustrative")).not.toBeInTheDocument();
  fireEvent.change(category, { target: { value: "B" } });
  await waitFor(() => expect(fetcher.mock.calls.some(([url]) => url.endsWith("/ready-reckoner?zone_code=B"))).toBe(true));
});
it("does not turn nullable loan and rent amounts into zero", async () => {
  mount({ nulls: true });
  await screen.findByRole("heading", { level: 1 });
  expect(screen.queryByTestId("re-loan-outstanding")).not.toBeInTheDocument();
  expect(screen.queryByTestId("re-rent-net-income")).not.toBeInTheDocument();
});
it("shows mutation failure and retains changed rent input", async () => {
  mount({ fail: true });
  fireEvent.click(await screen.findByRole("button", { name: "It changed" }));
  fireEvent.change(screen.getByLabelText("Monthly rent *"), { target: { value: "46000.50" } });
  fireEvent.click(within(screen.getByLabelText("Monthly rent *").closest("form")!).getByRole("button", { name: "Save" }));
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  expect(screen.getByLabelText("Monthly rent *")).toHaveValue("46000.50");
});

it("solves a missing term before adding a loan with the supplied first EMI date", async () => {
  const fetcher = mount();
  fireEvent.click(await screen.findByRole("button", { name: "+ Add another loan" }));
  fireEvent.change(screen.getByLabelText("Loan amount"), { target: { value: "5000000.25" } });
  const form = within(screen.getByLabelText("Loan amount").closest("form")!);
  fireEvent.change(form.getByLabelText("Rate"), { target: { value: "8.125" } });
  fireEvent.change(form.getByLabelText("Tenure"), { target: { value: "240" } });
  pickDate(screen.getByLabelText("Start date *"), "2026-11-01");
  fireEvent.click(screen.getByRole("button", { name: "Save loan" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => url.endsWith("/loans/solve") && init?.body === JSON.stringify({ amount: "5000000.25", rate: "8.125", months: 240 }))).toBe(true));
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => url.endsWith("/loan") && init?.method === "POST" && JSON.parse(String(init.body)).first_emi_date === "2026-11-01")).toBe(true));
});
it("edits loan terms through the solve sheet and closes a loan through DELETE", async () => {
  const fetcher = mount();
  fireEvent.click(await screen.findByRole("button", { name: "Home loan · bank" }));
  fireEvent.change(await screen.findByLabelText("Loan amount"), { target: { value: "5100000.25" } });
  fireEvent.click(screen.getByRole("button", { name: "Save loan" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => url.endsWith("/loan/loan-1") && init?.method === "PATCH" && JSON.parse(String(init.body)).amount === "5100000.25")).toBe(true));
  await waitFor(() => expect(screen.getByRole("button", { name: "Close" })).toBeEnabled());
  fireEvent.click(screen.getByRole("button", { name: "Close" }));
  expect(fetcher.mock.calls.some(([, init]) => init?.method === "DELETE")).toBe(false);
  fireEvent.click(await screen.findByRole("button", { name: "Keep loan" }));
  expect(fetcher.mock.calls.some(([, init]) => init?.method === "DELETE")).toBe(false);
  fireEvent.click(screen.getByRole("button", { name: "Close" }));
  expect(screen.getByText("Your net value will rise by the outstanding amount.")).toBeInTheDocument();
  fireEvent.click(await screen.findByRole("button", { name: "Close loan" }));
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => url.endsWith("/loan/loan-1") && init?.method === "DELETE")).toBe(true));
});
it("posts a typed ready reckoner rate only on save, with its decimal string intact", async () => {
  const fetcher = mount();
  fireEvent.change(await screen.findByLabelText("Rate"), { target: { value: "140000.123456" } });
  expect(fetcher.mock.calls.filter(([, init]) => init?.method === "POST")).toHaveLength(0);
  const saves = screen.getAllByRole("button", { name: "Save" });
  fireEvent.click(saves[saves.length - 1]);
  await waitFor(() => expect(fetcher.mock.calls.some(([url, init]) => url.endsWith("/ready-reckoner") && init?.body === JSON.stringify({ rate: "140000.123456", unit: "sqm", area_basis: "built_up" }))).toBe(true));
});

it("keeps loan edits and reports a failed solve without saving a fabricated solution", async () => {
  const fetcher = mount({ fail: true });
  fireEvent.click(await screen.findByRole("button", { name: "Home loan · bank" }));
  fireEvent.change(await screen.findByLabelText("Loan amount"), { target: { value: "" } });
  fireEvent.change(within(screen.getByRole("dialog")).getByLabelText("Rate"), { target: { value: "8.125" } });
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  expect(screen.getByLabelText("Loan amount")).toHaveValue("");
  expect(fetcher.mock.calls.some(([, init]) => init?.method === "PATCH")).toBe(false);
});
