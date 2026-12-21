import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router";
import { AuditPage } from "./AuditPage";
import { auditCopy as copy } from "./auditCopy";
import { auditMockup, auditChainValid, auditChainBroken, auditEmpty, auditLoading, AUDIT_NOW, AUDIT_DEFAULT_FILTER } from "./fixtures";
import { fetchAudit, exportAuditCsvUrl, verifyChain } from "./auditApi";
import type { AuditFilter, AuditResponse, ChainReport } from "./auditApi";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(data: AuditResponse | null = auditMockup, filter: AuditFilter = AUDIT_DEFAULT_FILTER, chain: ChainReport = auditChainValid) {
  return render(<MemoryRouter><AuditPage initialData={data} initialFilter={filter} initialChain={chain} nowIso={AUDIT_NOW} /></MemoryRouter>);
}
function filterChip(name: string) {
  const chip = screen.getAllByTestId("mf-ad-audit-filter").find(node => node.getAttribute("data-filter") === name);
  if (!chip) throw new Error(`Missing filter ${name}`);
  return chip;
}
it("shows every state 14 string and cell verbatim with the amended xray key", () => {
  show();
  expect(screen.getByRole("heading", { name: copy.title })).toBeVisible();
  expect(screen.getByText(copy.subtitle, { exact: true })).toBeVisible();
  expect(screen.getByTestId("mf-ad-audit-export")).toHaveAccessibleName(copy.exportCsv);
  for (const text of [copy.allPeople, copy.allModules, copy.last30Days]) expect(screen.getByRole("button", { name: text })).toHaveAttribute("aria-haspopup");
  expect(screen.getByTestId("mf-ad-audit-count")).toHaveTextContent("1,284 entries");
  const table = screen.getByTestId("mf-ad-audit-table");
  for (const name of copy.headers) expect(within(table).getByRole("columnheader", { name })).toBeVisible();
  const rows = screen.getAllByTestId("mf-ad-audit-row");
  expect(rows).toHaveLength(6);
  const expected = [
    ["30 Nov 09:04", "Ayush K.", "Owner", "Rules", "Scheduled xray.change_pct", "0.25 → 0.20 from 1 Jan", '"Fewer tiny changes in X-Ray"'],
    ["29 Nov 18:40", "N. R.", "Ops", "Data pipelines", "Committed ICICI Oct factsheet", "— → 60 schemes", '"Monthly by-hand"'],
    ["29 Nov 18:42", "N. R.", "Ops", "Data pipelines", "Undid Kotak Oct portfolio", "58 rows → removed", '"Wrong month in file"'],
    ["29 Nov 11:15", "S. M.", "Support", "Users", "Break-glass, 30 min", "—", '"SUP-1179 value mismatch"'],
    ["28 Nov 16:02", "Ayush K.", "Owner", "Flags", "Tutorial links on (staging)", "off → on", '"Videos ready for QA"'],
    ["28 Nov 08:55", "— system", "Sign-in", "Locked after 5 wrong codes", "—", "IP 49.36.•.•"],
  ];
  expected.forEach((cells, index) => cells.forEach(text => {
    if (text === "Scheduled xray.change_pct") {
      expect(within(rows[index]).getByText((_content, element) => {
        if (!element || element.textContent?.replace(/\s+/g, " ").trim() !== text) return false;
        return Array.from(element.children).every(child => child.textContent?.replace(/\s+/g, " ").trim() !== text);
      })).toBeVisible();
    } else expect(within(rows[index]).getByText(text, { exact: true })).toBeVisible();
  }));
});
it("has no edit or delete control anywhere", () => {
  show();
  const allowed = new Set(["mf-ad-audit-export", "mf-ad-audit-filter", "mf-ad-audit-more"]);
  for (const button of screen.queryAllByRole("button")) expect(allowed.has(button.getAttribute("data-testid") ?? "")).toBe(true);
  expect(screen.queryByRole("button", { name: /edit|delete/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("link", { name: /edit|delete/i })).not.toBeInTheDocument();
  expect(within(screen.getByTestId("mf-ad-audit-table")).queryAllByRole("button")).toHaveLength(0);
});
it.each([
  ["person", "Ayush K.", "person", "Ayush K."],
  ["module", "Rules", "module", "settings"],
  ["range", "Last 7 days", "since", "2026-11-24"],
])("the %s filter chip opens a picker and refetches with the chosen value", async (chip, label, key, value) => {
  const requests: URL[] = [];
  vi.stubGlobal("fetch", async (path: string) => {
    const url = new URL(path, "https://example.test");
    requests.push(url);
    if (url.pathname === "/admin/api/audit/verify") return new Response(JSON.stringify({ ok: true, checked: 1284, first_bad_id: null, head_id: 1284, head_hash: null }));
    if (url.pathname !== "/admin/api/audit") throw new Error("Unexpected endpoint");
    return new Response(JSON.stringify(auditEmpty));
  });
  show(); fireEvent.click(filterChip(chip));
  fireEvent.click(screen.getByRole("option", { name: label }));
  await waitFor(() => expect(requests.some(url => url.pathname === "/admin/api/audit" && url.searchParams.get(key) === value)).toBe(true));
  expect(await screen.findByText(copy.NEW_empty, { exact: true })).toBeVisible();
});
it("Export CSV is a link to the export URL for the current filter", () => {
  show(auditMockup, { person: "Ayush K.", module: "settings", since: "2026-11-01", until: "2026-11-30", cursor: "older rows" });
  const link = screen.getByRole("link", { name: copy.exportCsv });
  const url = new URL(link.getAttribute("href")!, "https://example.test");
  expect(link).toHaveAttribute("data-testid", "mf-ad-audit-export");
  expect(url.pathname).toBe("/admin/api/audit/export.csv");
  expect(["person", "module", "since", "until", "cursor"].map(key => url.searchParams.get(key))).toEqual(["Ayush K.", "settings", "2026-11-01", "2026-11-30", null]);
});
it("chain broken shows the first bad line number and a plain sentence", () => {
  show(auditMockup, AUDIT_DEFAULT_FILTER, auditChainBroken);
  expect(screen.getByTestId("mf-ad-audit-chain-notice")).toHaveTextContent(copy.NEW_chainBroken(417));
  expect(screen.getAllByTestId("mf-ad-audit-row")).toHaveLength(6);
});
it("empty and loading states have their own copy", () => {
  const view = show(auditEmpty);
  expect(screen.getByText(copy.NEW_empty, { exact: true })).toBeVisible();
  expect(screen.queryAllByTestId("mf-ad-audit-row")).toHaveLength(0);
  view.unmount();
  vi.stubGlobal("fetch", () => new Promise<Response>(() => {}));
  show(auditLoading);
  expect(screen.getByText(copy.NEW_loading, { exact: true })).toBeVisible();
  expect(screen.queryByText(copy.NEW_empty, { exact: true })).not.toBeInTheDocument();
});
it("pagination appends rows and keeps the current filter", async () => {
  let request: URL | undefined;
  vi.stubGlobal("fetch", async (path: string) => {
    request = new URL(path, "https://example.test");
    return new Response(JSON.stringify({ rows: [{ ...auditMockup.rows[5], id: 1278 }], total: 1284, next: null }));
  });
  show(auditMockup, { ...AUDIT_DEFAULT_FILTER, module: "settings" });
  fireEvent.click(screen.getByTestId("mf-ad-audit-more"));
  await waitFor(() => expect(screen.getAllByTestId("mf-ad-audit-row")).toHaveLength(7));
  expect(request?.searchParams.get("module")).toBe("settings");
  expect(request?.searchParams.get("cursor")).toBe("1279");
});
it("audit API encodes filters and preserves the response contract", async () => {
  let requested: URL | undefined;
  vi.stubGlobal("fetch", async (path: string) => {
    requested = new URL(path, "https://example.test");
    return new Response(JSON.stringify(auditMockup));
  });
  await expect(fetchAudit({ person: "Alpha & Beacon", module: "settings", since: "2026-11-01", until: "2026-11-30", cursor: "older+rows=" })).resolves.toEqual(auditMockup);
  expect(requested?.pathname).toBe("/admin/api/audit");
  expect(["person", "module", "since", "until", "cursor"].map(key => requested?.searchParams.get(key))).toEqual(["Alpha & Beacon", "settings", "2026-11-01", "2026-11-30", "older+rows="]);
  const exported = new URL(exportAuditCsvUrl({ person: "Alpha & Beacon", cursor: "older" }), "https://example.test");
  expect(exported.pathname).toBe("/admin/api/audit/export.csv");
  expect(exported.searchParams.get("person")).toBe("Alpha & Beacon");
  expect(exported.searchParams.get("cursor")).toBeNull();
});
it("verifyChain reads the first bad line from the verification endpoint", async () => {
  vi.stubGlobal("fetch", async (path: string) => {
    if (path !== "/admin/api/audit/verify") throw new Error("Unexpected endpoint");
    return new Response(JSON.stringify(auditChainBroken));
  });
  await expect(verifyChain()).resolves.toEqual(auditChainBroken);
});
