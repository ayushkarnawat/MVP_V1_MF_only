import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import wirePage from "../../fixtures/wire/admin_tax_rules_page.json";
import { TaxRulesPage } from "./TaxRulesPage";
import { settingsOps, settingsOwner, settingsReviewer, settingsSupport } from "./fixtures";
import { taxRulesCopy as copy } from "./taxRulesCopy";
import { fractionToPercent, percentToFraction, sentValue, type TaxRuleVersion, type TaxRulesPageData } from "./taxRulesApi";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
// The real backend sample (seeded v2026.1, as an Owner sees it).
const ownerPage = wirePage as TaxRulesPageData;
const readOnlyPage: TaxRulesPageData = { ...ownerPage, can_edit: false };
function show(data: TaxRulesPageData, me = settingsOwner) {
  return render(<MemoryRouter><TaxRulesPage initialData={data} me={me} /></MemoryRouter>);
}
type Call = { path: string; method: string; body: unknown };
function stubFetch(reply: (call: Call) => Response): Call[] {
  const calls: Call[] = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => {
    const call = { path, method: init.method ?? "GET", body: init.body ? JSON.parse(String(init.body)) : null };
    calls.push(call);
    return reply(call);
  });
  return calls;
}

it("shows the real seeded rules: version, dates, CA note and every row", () => {
  show(ownerPage);
  expect(screen.getByRole("heading", { name: copy.title })).toBeVisible();
  const [version] = screen.getAllByTestId("mf-ad-taxrules-version");
  expect(version).toHaveTextContent("v2026.1 · From 1 Apr 2026");
  expect(version).toHaveTextContent(copy.statusLabels.active);
  expect(version).toHaveTextContent("approved by the CA, 1 Dec 2026");
  const rows = screen.getAllByTestId("mf-ad-taxrules-row");
  expect(rows).toHaveLength(ownerPage.versions[0].rows.length);
  expect(rows[0]).toHaveTextContent("Equity-oriented12 months20%12.5%₹1,25,000Change");
  expect(screen.getByText("Specified mutual fund (bought before 2023-04-01)")).toBeVisible();
  for (const made_up of ["38 cases · all pass", "N. R.", "Tax rules · 2 versions"]) expect(screen.queryByText(made_up, { exact: false })).not.toBeInTheDocument();
});

it.each([settingsOps, settingsSupport, settingsReviewer])("$role sees the rules read-only", (me) => {
  const calls = stubFetch(() => new Response("{}"));
  show(readOnlyPage, me);
  expect(screen.getByTestId("mf-ad-taxrules-note")).toHaveTextContent(copy.noteReadOnly);
  expect(screen.queryByTestId("mf-ad-taxrules-change")).not.toBeInTheDocument();
  fireEvent.click(screen.getAllByTestId("mf-ad-taxrules-view")[0]);
  const drawer = screen.getByTestId("mf-ad-taxrules-drawer");
  expect(within(drawer).getByLabelText(copy.fields.ltcg_rate)).toHaveValue("12.5");
  expect(within(drawer).getByLabelText(copy.fields.ltcg_rate)).toHaveAttribute("readonly");
  expect(within(drawer).queryByTestId("mf-ad-taxrules-save")).not.toBeInTheDocument();
  expect(calls).toEqual([]);
});

it("an Owner changes a rate with a start date and a reason; only the changed value is sent", async () => {
  const calls = stubFetch((call) => call.method === "POST"
    ? new Response(JSON.stringify({ tax_year: "2026-27", version_no: 2, version_label: "v2026.2" }), { status: 201 })
    : new Response(JSON.stringify(ownerPage)));
  show(ownerPage);
  expect(screen.getByTestId("mf-ad-taxrules-note")).toHaveTextContent(copy.noteOwner);
  fireEvent.click(screen.getAllByTestId("mf-ad-taxrules-change")[0]);
  const drawer = screen.getByTestId("mf-ad-taxrules-drawer");
  expect(within(drawer).getByTestId("mf-ad-taxrules-owner-note")).toHaveTextContent(copy.ownerApproves);
  fireEvent.change(within(drawer).getByLabelText(copy.fields.ltcg_rate), { target: { value: "15" } });
  fireEvent.click(within(drawer).getByTestId("mf-ad-taxrules-save"));
  expect(within(drawer).getByRole("alert")).toHaveTextContent(copy.errors.date_required);
  fireEvent.change(within(drawer).getByTestId("mf-ad-taxrules-effective-from"), { target: { value: "2027-04-01" } });
  fireEvent.click(within(drawer).getByTestId("mf-ad-taxrules-save"));
  expect(within(drawer).getByRole("alert")).toHaveTextContent(copy.errors.reason_required);
  expect(calls).toEqual([]);
  fireEvent.change(within(drawer).getByTestId("mf-ad-taxrules-reason"), { target: { value: "  Budget 2027  " } });
  fireEvent.click(within(drawer).getByTestId("mf-ad-taxrules-save"));
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(copy.saved("v2026.2", "1 Apr 2027")));
  expect(calls[0]).toEqual({
    path: "/admin/api/tax-rules/2026-27/1/change", method: "POST",
    body: { changes: [{ tax_class: "equity_oriented", bought_from: null, bought_before: null, values: { ltcg_rate: "0.15" } }], effective_from: "2027-04-01", reason: "Budget 2027" },
  });
  expect(calls[1]).toMatchObject({ path: "/admin/api/tax-rules/page", method: "GET" });
});

it.each([
  ["case_suite_fails", 422],
  ["invalid_effective_from", 422],
  ["stale_version", 409],
  ["no_change", 422],
])("shows plain words when the server refuses with %s", async (detail, status) => {
  stubFetch(() => new Response(JSON.stringify({ detail }), { status }));
  show(ownerPage);
  fireEvent.click(screen.getAllByTestId("mf-ad-taxrules-change")[0]);
  const drawer = screen.getByTestId("mf-ad-taxrules-drawer");
  fireEvent.change(within(drawer).getByLabelText(copy.fields.long_term_after_months), { target: { value: "24" } });
  fireEvent.change(within(drawer).getByTestId("mf-ad-taxrules-effective-from"), { target: { value: "2027-01-01" } });
  fireEvent.change(within(drawer).getByTestId("mf-ad-taxrules-reason"), { target: { value: "Try" } });
  fireEvent.click(within(drawer).getByTestId("mf-ad-taxrules-save"));
  await waitFor(() => expect(within(drawer).getByRole("alert")).toHaveTextContent(copy.errors[detail]));
});

it("refuses text that is not a number before calling the server", () => {
  const calls = stubFetch(() => new Response("{}"));
  show(ownerPage);
  fireEvent.click(screen.getAllByTestId("mf-ad-taxrules-change")[0]);
  const drawer = screen.getByTestId("mf-ad-taxrules-drawer");
  fireEvent.change(within(drawer).getByLabelText(copy.fields.stcg_rate), { target: { value: "twenty" } });
  fireEvent.click(within(drawer).getByTestId("mf-ad-taxrules-save"));
  expect(within(drawer).getByRole("alert")).toHaveTextContent(copy.errors.invalid_number);
  expect(calls).toEqual([]);
});

it("marks an Owner-changed version, shows its reason, and keeps only the active version editable", () => {
  const active = ownerPage.versions[0];
  const changed: TaxRuleVersion = { ...active, version_no: 2, version_label: "v2026.2", effective_from: "2027-01-01", changed_by_owner: true, change_reason: "Budget 2027", activated_by_name: "Invented owner" };
  const retired: TaxRuleVersion = { ...active, status: "retired", effective_to: "2026-12-31" };
  show({ ...ownerPage, versions: [changed, retired] });
  const [first, second] = screen.getAllByTestId("mf-ad-taxrules-version");
  expect(within(first).getByTestId("mf-ad-taxrules-owner-changed")).toHaveTextContent(`${copy.ownerChanged} ${copy.changedBy}: Invented owner. ${copy.reasonLabel}: “Budget 2027”`);
  expect(second).toHaveTextContent("v2026.1 · 1 Apr 2026 to 31 Dec 2026");
  expect(second).toHaveTextContent(copy.statusLabels.retired);
  expect(within(second).queryByTestId("mf-ad-taxrules-change")).not.toBeInTheDocument();
  expect(within(first).getAllByTestId("mf-ad-taxrules-change").length).toBeGreaterThan(0);
});

it("a Reviewer approves a draft with a reason (the CA review flow is kept)", async () => {
  const draft: TaxRuleVersion = { ...ownerPage.versions[0], version_no: 2, version_label: "v2026.2", status: "draft" };
  const calls = stubFetch((call) => call.method === "POST" ? new Response(null, { status: 204 }) : new Response(JSON.stringify(readOnlyPage)));
  show({ ...readOnlyPage, versions: [draft, ...readOnlyPage.versions] }, settingsReviewer);
  fireEvent.click(screen.getByTestId("mf-ad-taxrules-approve"));
  fireEvent.click(screen.getByRole("button", { name: copy.confirm }));
  expect(calls).toEqual([]);
  fireEvent.change(screen.getByRole("textbox", { name: copy.reviewReason }), { target: { value: "Case suite reviewed" } });
  fireEvent.click(screen.getByRole("button", { name: copy.confirm }));
  await waitFor(() => expect(calls[0]).toEqual({ path: "/admin/api/tax-rules/2026-27/2/approve", method: "POST", body: { reason: "Case suite reviewed" } }));
});

it("loads the page from the backend and says so when it cannot", async () => {
  stubFetch(() => new Response(JSON.stringify({ detail: "boom" }), { status: 500 }));
  render(<MemoryRouter><TaxRulesPage me={settingsOwner} /></MemoryRouter>);
  expect(screen.getByRole("status")).toHaveTextContent(copy.loading);
  expect(await screen.findByRole("alert")).toHaveTextContent(copy.loadError);
});

it.each([
  ["0.200000", "20"], ["0.125000", "12.5"], ["0.000010", "0.001"], ["0.040000", "4"], ["1", "100"], ["0", "0"],
])("fraction %s is %s per cent", (fraction, percent) => expect(fractionToPercent(fraction)).toBe(percent));
it.each([
  ["20", "0.2"], ["12.5", "0.125"], ["0.001", "0.00001"], ["4", "0.04"], ["100", "1"], ["0", "0"], ["1e3", null], ["-1", null],
])("percent %s is fraction %s", (percent, fraction) => expect(percentToFraction(percent)).toBe(fraction));
it("sends whole numbers, dates and empty boxes in the backend's shape", () => {
  expect(sentValue("long_term_after_months", "24")).toBe(24);
  expect(sentValue("long_term_after_months", "2.5")).toBeUndefined();
  expect(sentValue("elss_lock_in_years", "")).toBeNull();
  expect(sentValue("exemption_amount", "150000")).toBe("150000");
  expect(sentValue("grandfather_date", "2018-01-31")).toBe("2018-01-31");
  expect(sentValue("ltcg_section", " 198 ")).toBe("198");
});
