import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { ContentPage } from "./ContentPage";
import { contentConsents, contentOwner } from "./fixtures";
import { contentCopy as copy } from "./contentCopy";
import { publishContent, approveContent, testSend } from "./contentApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(data = contentConsents) { return render(<MemoryRouter><ContentPage initialData={data} me={contentOwner} /></MemoryRouter>); }
it("state 15 shows versioned consent copy and preserves the legal block", () => {
  show(); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible();
  expect(screen.getByTestId("mf-ad-content-seg")).toBeVisible(); for (const text of copy.segments) expect(screen.getByText(text, { exact: true })).toBeVisible();
  for (const head of copy.headers) expect(screen.getByRole("columnheader", { name: head })).toBeVisible();
  const rows = screen.getAllByTestId("mf-ad-content-row"); expect(rows).toHaveLength(4);
  rows.forEach((row, i) => { const data = contentConsents.rows[i]; for (const text of [data.label, data.version_label, data.effective_label, data.accepted_label]) expect(row).toHaveTextContent(text); });
  for (const text of [copy.selectedTitle, copy.draft, copy.effectiveFrom, copy.onRelease, copy.whoMustAccept, copy.firstUse, copy.publishNote]) expect(screen.getByText(text, { exact: true })).toBeVisible();
  expect(screen.getByText((_, node) => node?.className === "ad-c-note" && node.textContent === copy.vaultText)).toBeVisible();
  expect(screen.getByTestId("mf-ad-content-preview")).toHaveTextContent(copy.preview);
  expect(screen.getByTestId("mf-ad-content-publish")).toHaveAttribute("aria-disabled", "true");
  expect(screen.queryByText("Connect your email", { exact: true })).not.toBeInTheDocument();
});
it("unapproved legal content cannot publish even if its button is clicked", () => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch); show(); fireEvent.click(screen.getByTestId("mf-ad-content-publish")); expect(fetch).not.toHaveBeenCalled();
});
it("a legally approved draft still needs a reason before publication", async () => {
  const writes: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { writes.push({ path, body: JSON.parse(String(init.body)) }); return new Response(JSON.stringify({ ...contentConsents.selected, status: "published" })); });
  show({ ...contentConsents, selected: { ...contentConsents.selected, approved_by: "legal-alpha", status: "approved" } }); fireEvent.click(screen.getByTestId("mf-ad-content-publish"));
  const publish = screen.getByRole("button", { name: copy.NEW_confirm }); fireEvent.click(publish); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Legal approval checked" } }); fireEvent.click(publish);
  await waitFor(() => expect(writes).toEqual([{ path: `/admin/api/content/${contentConsents.selected.id}/publish`, body: { reason: "Legal approval checked" } }]));
});
it("publishing, approval and test sends reject blank reasons; test send has no recipient parameter", async () => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch); await expect(publishContent("v1", " ")).rejects.toThrow("Reason required"); await expect(approveContent("v1", " ")).rejects.toThrow("Reason required"); await expect(testSend("v1", " ")).rejects.toThrow("Reason required"); expect(fetch).not.toHaveBeenCalled();
  fetch.mockResolvedValue(new Response(null, { status: 204 })); await testSend("v1", "Check template");
  expect(JSON.parse(String(fetch.mock.calls[0][1].body))).toEqual({ reason: "Check template" });
});

it("template test-send asks for a reason and sends only to the acting admin", async () => {
  const writes: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { writes.push({ path, body: JSON.parse(String(init.body)) }); return new Response(null, { status: 204 }); });
  show({ ...contentConsents, selected: { ...contentConsents.selected, kind: "email_template", key: "monthly_reminder", needs_legal_ok: false } });
  fireEvent.click(screen.getByTestId("mf-ad-content-test-send")); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm })); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Template checked" } }); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm }));
  await waitFor(() => expect(writes).toEqual([{ path: `/admin/api/content/${contentConsents.selected.id}/test-send`, body: { reason: "Template checked" } }]));
});
