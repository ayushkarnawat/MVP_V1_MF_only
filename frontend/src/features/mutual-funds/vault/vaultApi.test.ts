import { afterEach, expect, it, vi } from "vitest";
import * as api from "./vaultApi";
import { invalidateApiCache } from "../../../lib/apiClient";

afterEach(() => { vi.unstubAllGlobals(); invalidateApiCache(); });
function server(body: unknown, status = 200) {
  const fetch = vi.fn().mockImplementation(async () => new Response(status === 204 ? null : JSON.stringify(body), { status }));
  vi.stubGlobal("fetch", fetch);
  return fetch;
}
it("creates a household member for a Vault document through the household endpoint", async () => {
  const fetch = server({ id: "new-member" });
  expect(await api.createVaultMember("Kavya", "child")).toEqual({ id: "new-member" });
  expect(fetch.mock.calls[0][0]).toContain("/household-members");
  expect(fetch.mock.calls[0][1].method).toBe("POST");
  expect(new Headers(fetch.mock.calls[0][1].headers).get("Content-Type")).toBe("application/json");
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ name: "Kavya", relationship: "child", relationship_other_label: null });
});
it("records the exact consent document and version shown to the user", async () => {
  const fetch = server(null, 204);
  await api.postVaultConsent("vault_forwarding", "7");
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ document_type: "vault_forwarding", document_version: "7" });
});
it("sends the server's period dates, not a display period", async () => {
  const fetch = server({});
  await api.uploadVaultDocument({ file: new File(["pdf"], "soa.pdf"), kind: "soa", member_id: "m", folio_id: null, title: "SOA", period_from: "2026-01-01", period_to: "2026-10-31", remember: false });
  const form = fetch.mock.calls[0][1].body as FormData;
  expect(form.get("period_from")).toBe("2026-01-01");
  expect(form.get("period_to")).toBe("2026-10-31");
  expect(form.has("period")).toBe(false);
});
it("scopes by-folio and supports folio assignment", async () => {
  const fetch = server({ rows: [], counts: { have: 0, requested: 0, missing: 0 } });
  expect(await api.getVaultByFolio("member-1")).toMatchObject({ rows: [] });
  expect(fetch.mock.calls[0][0]).toContain("/vault/by-folio?member_id=member-1");
  await api.assignVaultDocument("doc", "member-1", "folio-1");
  expect(JSON.parse(fetch.mock.calls[1][1].body)).toEqual({ member_id: "member-1", folio_id: "folio-1" });
});
it("creates an inbox with a JSON body and exposes held-item operations", async () => {
  const fetch = server({ id: "inbox", items: [] });
  await api.ensureVaultInbox();
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({});
  await api.unlockVaultInboxItem("held", { password: "synthetic", remember: false });
  expect(fetch.mock.calls[1][0]).toContain("/vault/inbox/items/held/unlock");
  await api.assignVaultInboxItem("held", "member-1");
  expect(fetch.mock.calls[2][0]).toContain("/vault/inbox/items/held/assign");
});
it("reads the Vault consent status without caching it", async () => {
  const body = { storing: "withdrawn", forwarding: "withdrawn", withdrawn_at: "2026-12-16T06:00:00Z", delete_after: "2027-01-15T06:00:00Z", documents_left: 2, on_hold: false };
  const fetch = server(body);
  expect(await api.getVaultConsentStatus()).toEqual(body);
  expect(fetch.mock.calls[0][0]).toContain("/vault/consent/status");
  expect(fetch.mock.calls[0][1].cache).toBe("no-store");
});
it("withdraws a Vault consent with the user's choice about the documents", async () => {
  const fetch = server({ storing: "withdrawn", forwarding: "withdrawn", withdrawn_at: null, delete_after: null, documents_left: 0, on_hold: false });
  await api.withdrawVaultConsent("vault_storing", true);
  expect(fetch.mock.calls[0][0]).toContain("/vault/consent/withdraw");
  expect(fetch.mock.calls[0][1].method).toBe("POST");
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ document_type: "vault_storing", delete_now: true });
});
it("deletes the kept documents now after a withdrawal", async () => {
  const fetch = server({ deleted: 3 });
  expect(await api.deleteVaultDocumentsNow()).toEqual({ deleted: 3 });
  expect(fetch.mock.calls[0][0]).toContain("/vault/consent/delete-now");
  expect(fetch.mock.calls[0][1].method).toBe("POST");
});
