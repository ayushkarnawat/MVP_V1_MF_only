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
  await waitFor(() => expect(writes).toEqual([{ path: "/admin/api/tax-rules/v2/approve", body: { reason: "Case suite reviewed" } }]));
});
it("the unregistered tax adapter shows not-available copy without approval controls", () => { show(settingsReviewer, taxRulesNotAvailable); expect(screen.getByText(copy.NEW_notAvailable)).toBeVisible(); expect(screen.queryByTestId("mf-ad-taxrules-approve")).not.toBeInTheDocument(); });
it("tax APIs preserve reasons and adapter routes", async () => {
  const calls: { path: string; body: unknown }[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { calls.push({ path, body: init.body ? JSON.parse(String(init.body)) : null }); return init.method === "POST" ? new Response(null, { status: 204 }) : new Response(JSON.stringify(taxRulesAwaitingCa)); });
  await expect(fetchTaxRules()).resolves.toEqual(taxRulesAwaitingCa); await approveTaxRules("v2", "Checked"); await sendBackTaxRules("v2", "Clarify section reference");
  expect(calls).toEqual([{ path: "/admin/api/tax-rules", body: null }, { path: "/admin/api/tax-rules/v2/approve", body: { reason: "Checked" } }, { path: "/admin/api/tax-rules/v2/send-back", body: { reason: "Clarify section reference" } }]);
});
