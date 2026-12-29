import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { ContentPage } from "./ContentPage";
import { contentConsents, contentOwner } from "./fixtures";
import { contentCopy as copy } from "./contentCopy";
import { publishContent, approveContent, testSend, pickInitialRow } from "./contentApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

function approvedVault() { return { ...contentConsents.selected, approved_by: "legal-alpha", status: "approved" as const, effective_label: "3 Dec 2026" }; }
async function publishWithReason() {
  fireEvent.click(screen.getByTestId("mf-ad-content-publish"));
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Release" } });
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm }));
}

it("does not offer the old New consent version button (it recorded an approval)", () => {
  show(); expect(screen.queryByRole("button", { name: copy.newConsent })).not.toBeInTheDocument();
});

it("rows loaded from the API are labelled, open on the Vault draft, and select by mouse and keyboard", async () => {
  const rows = [
    { ...contentConsents.rows[3], id: "mfc", label: "MF Central fetch" },
    { ...contentConsents.rows[2], id: "fwd" },
    { ...contentConsents.rows[1], id: "store" },
  ];
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(rows)));
  render(<MemoryRouter><ContentPage me={contentOwner} /></MemoryRouter>);
  const buttons = await screen.findAllByRole("button", { name: /Vault:|MF Central/ });
  expect(buttons.map(b => b.textContent)).toEqual(["MF Central fetch", "Vault: forwarding statements by email", "Vault: storing documents"]);
  expect(screen.getByText("Vault: forwarding statements by email · v1 draft", { exact: true })).toBeVisible();
  expect(screen.queryByText(/undefined/)).not.toBeInTheDocument();
  fireEvent.click(buttons[2]);
  expect(screen.getByText("Vault: storing documents · v1 draft", { exact: true })).toBeVisible();
  buttons[0].focus(); expect(buttons[0]).toHaveFocus(); expect(buttons[0].tagName).toBe("BUTTON");
});

it("prefers a worded Vault draft or approved row over an empty placeholder", () => {
  const [, store, fwd, mfc] = contentConsents.rows;
  expect(pickInitialRow([mfc, fwd, store])?.id).toBe(fwd.id);
  expect(pickInitialRow([mfc, { ...store, status: "approved" }])?.id).toBe(store.id);
  expect(pickInitialRow([mfc])?.id).toBe(mfc.id);
  expect(pickInitialRow([])).toBeNull();
});

it("after publishing, the page shows Published and the action turns off", async () => {
  const calls: string[] = [];
  vi.stubGlobal("fetch", async (path: string) => { calls.push(path); return new Response(JSON.stringify({ ...approvedVault(), status: "published", version_label: "v1", published_at: "2026-12-04T10:00:00+05:30" })); });
  show({ ...contentConsents, selected: approvedVault() });
  await publishWithReason();
  await waitFor(() => expect(screen.getByTestId("mf-ad-content-publish")).toHaveAttribute("aria-disabled", "true"));
  expect(screen.getByTestId("mf-ad-content-publish")).toHaveTextContent(copy.NEW_published);
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  fireEvent.click(screen.getByTestId("mf-ad-content-publish"));
  expect(calls).toHaveLength(1);
});

it("approval uses the returned row", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(approvedVault())));
  show();
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_approve }));
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Legal OK" } });
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm }));
  await waitFor(() => expect(screen.getByTestId("mf-ad-content-publish")).not.toHaveAttribute("aria-disabled"));
  expect(screen.getAllByText("3 Dec 2026").length).toBeGreaterThan(0);
});

it("a 422 not-publishable refusal reads as plain words", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ detail: "Content is not publishable" }), { status: 422 }));
  show({ ...contentConsents, selected: approvedVault() });
  await publishWithReason();
  expect(await screen.findByText(copy.NEW_notPublishable)).toBeVisible();
  expect(screen.queryByText("Admin request failed (422)")).not.toBeInTheDocument();
});
function show(data = contentConsents) { return render(<MemoryRouter><ContentPage initialData={data} me={contentOwner} /></MemoryRouter>); }
it("state 15 shows versioned consent copy and preserves the legal block", () => {
  show(); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible();
  expect(screen.getByTestId("mf-ad-content-seg")).toBeVisible(); for (const text of copy.segments) expect(screen.getByText(text, { exact: true })).toBeVisible();
  for (const head of copy.headers) expect(screen.getByRole("columnheader", { name: head })).toBeVisible();
  const rows = screen.getAllByTestId("mf-ad-content-row"); expect(rows).toHaveLength(4);
  rows.forEach((row, i) => { const data = contentConsents.rows[i]; for (const text of [data.label, data.version_label, data.effective_label, data.accepted_label]) expect(row).toHaveTextContent(text); });
  for (const text of [copy.selectedTitle, copy.draft, copy.effectiveFrom, copy.onRelease, copy.whoMustAccept, copy.firstUse, copy.publishNote]) expect(screen.getByText(text, { exact: true })).toBeVisible();
  expect(screen.getByText((_, node) => node?.className === "ufa-c-note" && node.textContent === copy.vaultText)).toBeVisible();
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
// fix/admin-rc7: the page explains the approve-then-publish path and can create missing Vault drafts.
it("explains how to publish the Vault consent, and offers to create the drafts when they are missing", async () => {
  const posts: string[] = [];
  let seeded = false;
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => {
    if (init?.method === "POST") { posts.push(path); seeded = true; return new Response(JSON.stringify({ created: ["vault_storing:v1"] })); }
    return new Response(JSON.stringify(seeded ? contentConsents.rows : []));
  });
  render(<MemoryRouter><ContentPage me={contentOwner} /></MemoryRouter>);
  expect(screen.getByTestId("mf-ad-content-help")).toHaveTextContent("Record approval");
  fireEvent.click(await screen.findByTestId("mf-ad-content-seed"));
  await waitFor(() => expect(posts).toEqual(["/admin/api/content/seed"]));
  expect(await screen.findAllByText("Vault: storing documents")).not.toHaveLength(0);
});

it("lists mira_explainer drafts when Mira explainers is selected", async () => {
  const calls: string[] = [];
  vi.stubGlobal("fetch", async (path: string) => {
    calls.push(path);
    return new Response(JSON.stringify([]));
  });
  show();
  fireEvent.click(screen.getByRole("tab", { name: "Mira explainers" }));
  await waitFor(() => expect(calls).toContain("/admin/api/content?kind=mira_explainer"));
});
