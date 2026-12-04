import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { TaxRulesPage } from "./TaxRulesPage";
import { taxRulesAwaitingCa, taxRulesNotAvailable, settingsOwner, settingsReviewer, settingsOps } from "./fixtures";
import { taxRulesCopy as copy } from "./taxRulesCopy";
import { approveTaxRules, fetchTaxRules, sendBackTaxRules } from "./taxRulesApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(me = settingsReviewer, initialData = taxRulesAwaitingCa) { return render(<MemoryRouter><TaxRulesPage initialData={initialData} me={me} /></MemoryRouter>); }
it("state 9 shows the stepper, six tax rows and exact approval copy", () => {
  show(); for (const text of [copy.title, copy.subtitle, copy.caseSuite, ...copy.segments, copy.comparisonTitle, copy.waiting, copy.approvalBody, copy.taxNote, copy.caseSuiteResult, copy.reviewerName]) expect(screen.getByText(text, { exact: true })).toBeVisible();
  const steps = screen.getAllByTestId("mf-ad-taxrules-step"); expect(steps).toHaveLength(3); copy.steps.forEach((text, i) => expect(steps[i]).toHaveTextContent(text));
  for (const head of copy.headers) expect(screen.getByRole("columnheader", { name: head })).toBeVisible(); for (const row of taxRulesAwaitingCa.rows) for (const text of row) expect(screen.getAllByText(text, { exact: true }).length).toBeGreaterThan(0);
  expect(screen.getByTestId("mf-ad-taxrules-approve")).toHaveAttribute("aria-disabled", "false"); expect(screen.getByTestId("mf-ad-taxrules-send-back")).toHaveTextContent(copy.sendBack);
});
it.each([settingsOwner, settingsOps, { ...settingsReviewer, id: taxRulesAwaitingCa.drafted_by }])("$role cannot approve without being an independent Reviewer", me => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch); show(me); const approve = screen.getByTestId("mf-ad-taxrules-approve"); expect(approve).toHaveAttribute("aria-disabled", "true"); fireEvent.click(approve); expect(fetch).not.toHaveBeenCalled();
});
it("an independent Reviewer supplies a reason before approval", async () => {
  const writes: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { writes.push({ path, body: JSON.parse(String(init.body)) }); return new Response(null, { status: 204 }); });
  show(); fireEvent.click(screen.getByTestId("mf-ad-taxrules-approve")); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm })); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Case suite reviewed" } }); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm }));
  await waitFor(() => expect(writes).toEqual([{ path: "/admin/api/tax-rules/2026-27/2/approve", body: { reason: "Case suite reviewed" } }]));
});
it("the unregistered tax adapter shows not-available copy without approval controls", () => { show(settingsReviewer, taxRulesNotAvailable); expect(screen.getByText(copy.NEW_notAvailable)).toBeVisible(); expect(screen.queryByTestId("mf-ad-taxrules-approve")).not.toBeInTheDocument(); });
it("tax APIs use the backend routes: tax_year query, /{year}/{version}/approve and send-back with a note", async () => {
  const calls: { path: string; body: unknown }[] = [];
  const version = { tax_year: "2026-27", version_no: 2, status: "draft", drafted_by: "ops-alpha", rows: [
    { tax_class: "equity_oriented", long_term_after_months: 12, stcg_rate: "0.2000", ltcg_rate: "0.125", exemption_amount: "125000.00" },
    { tax_class: "specified", long_term_after_months: null, stcg_rate: null, ltcg_rate: null, exemption_amount: null },
  ] };
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => {
    calls.push({ path, body: init.body ? JSON.parse(String(init.body)) : null });
    if (init.method === "POST") return new Response(null, { status: 204 });
    if (path.endsWith("/case-suite")) return new Response(JSON.stringify([{ passed: true }, { passed: true }]));
    if (path.includes("tax_year=2026-27")) return new Response(JSON.stringify([{ ...version, version_no: 1, status: "active" }, version]));
    return new Response(JSON.stringify([]));
  });
  const data = await fetchTaxRules(new Date("2026-12-04T06:00:00Z"));
  expect(data).toMatchObject({ available: true, id: "2026-27/2", tax_year: "2026-27", status: "draft", case_count: 2, cases_pass: true });
  expect(data.rows).toEqual([["Equity-oriented", "12 months", "20%", "12.5%", "₹1,25,000", "—"], ["Specified mutual fund", "—", "—", "—", "—", "—"]]);
  await approveTaxRules(data.id, "Checked"); await sendBackTaxRules(data.id, "Clarify section reference");
  expect(calls).toEqual([
    { path: "/admin/api/tax-rules?tax_year=2026-27", body: null },
    { path: "/admin/api/tax-rules/2026-27/2/case-suite", body: null },
    { path: "/admin/api/tax-rules/2026-27/2/approve", body: { reason: "Checked" } },
    { path: "/admin/api/tax-rules/2026-27/2/send-back", body: { note: "Clarify section reference" } },
  ]);
});
it("falls back to the previous tax year and shows not-available when there is no draft", async () => {
  const paths: string[] = [];
  vi.stubGlobal("fetch", async (path: string) => { paths.push(path); return new Response(JSON.stringify([])); });
  await expect(fetchTaxRules(new Date("2027-03-31T20:00:00Z"))).resolves.toMatchObject({ available: false, status: "not_available" });
  expect(paths).toEqual(["/admin/api/tax-rules?tax_year=2027-28", "/admin/api/tax-rules?tax_year=2026-27"]);
});
