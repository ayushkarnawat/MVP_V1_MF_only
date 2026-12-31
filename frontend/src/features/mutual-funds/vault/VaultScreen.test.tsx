import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { VaultScreen } from "./VaultScreen";
import * as api from "./vaultApi";
import { vaultCardBCopy } from "./vaultCopy";

const state = vi.hoisted(() => ({ scope: { memberId: "m", viewMode: "member", members: [{ id: "m", name: "Rahul" }], flags: { vault_forwarding: true }, refreshMembers: vi.fn() }, navigate: vi.fn(), pending: vi.fn(), openImport: vi.fn() }));
vi.mock("../../../shell/scope/ScopeContext", () => ({ useScope: () => state.scope, useImport: () => ({ openImport: state.openImport }), useOptionalImport: () => ({ openImport: state.openImport }) }));
vi.mock("../../../shell/nav/useAppNavigate", () => ({ useAppNavigate: () => state.navigate }));
// The stand-in frame keeps the real frame's one "Data as on" bar (mf-fr-asof-bar) so the page is checked against it.
vi.mock("../frame/MutualFundsFrame", () => ({ MutualFundsFrame: ({ children }: { children: React.ReactNode }) => <><div data-testid="mf-fr-asof-bar">Data as on</div>{children}</> }));
vi.mock("../../../lib/pendingImportFile", () => ({ setPendingImportFile: state.pending }));
vi.mock("react-router", async importOriginal => ({ ...await importOriginal<object>(), useLocation: () => ({ pathname: "/portfolio/mutual-funds/vault", search: "" }) }));
vi.mock("./vaultApi");
const doc = { id: "d", kind: "soa", title: "Alpha statement", member_id: "m", folio_masked: "••••2210", issuer: "CAMS", period_label: null, report_kind: null, how_it_came: "upload", added_on: "2026-12-03T00:00:00Z", status: "filed" };
beforeEach(() => {
  vi.clearAllMocks(); state.scope.flags.vault_forwarding = true;
  vi.mocked(api.listVaultDocuments).mockResolvedValue([doc]);
  vi.mocked(api.getVaultByFolio).mockResolvedValue({ rows: [], counts: { have: 0, requested: 0, missing: 0 } });
  const empty = { bytes: 0, files: 0 };
  vi.mocked(api.getVaultStorage).mockResolvedValue({ used_bytes: 0, limit_bytes: 524288000, pct: "0", statements: empty, uploads: empty, reports: empty, large_photos: empty, old_reports: empty, sold_funds: empty });
  vi.mocked(api.listOpenVaultRequests).mockResolvedValue([]);
  vi.mocked(api.getVaultInbox).mockResolvedValue({ id: "i", address: "statements+invented@example.test", accepting: false, notify_attention: true, gmail_code: null, items: [] });
  vi.mocked(api.getVaultConsents).mockResolvedValue([
    { document_type: "vault_storing", document_version: "3", content: "**Keep documents in your Vault**\n\n- Published storage text.", accepted: false },
    { document_type: "vault_forwarding", document_version: "4", content: "**Receive documents by email**\n\n- Published forwarding text.", accepted: false },
  ]);
});
it("loads real scoped data and opens a document from its row", async () => {
  vi.mocked(api.getVaultDocumentFile).mockResolvedValue(new Blob(["pdf"], { type: "application/pdf" }));
  vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:invented"); vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});
  render(<VaultScreen />);
  await screen.findByTestId("mf-vault-doc-row");
  expect(api.listVaultDocuments).toHaveBeenCalledWith(expect.objectContaining({ member_id: "m" }), expect.any(AbortSignal));
  fireEvent.click(screen.getAllByRole("button", { name: "View" }).at(-1)!);
  expect(await screen.findByTestId("mf-vault-viewer")).toBeInTheDocument();
  expect(api.getVaultDocumentFile).toHaveBeenCalledWith("d");
  fireEvent.click(screen.getByTestId("mf-vault-move"));
  expect(screen.getByRole("heading", { name: "Move to another member" })).toBeInTheDocument();
  expect(screen.queryByText(/arrived by forwarding/)).toBeNull();
  expect(screen.queryByText("Not ours: delete")).toBeNull();
});
it("shows published storing consent and records its displayed version before upload", async () => {
  render(<VaultScreen />); await screen.findByTestId("mf-vault-doc-row");
  fireEvent.click(screen.getByTestId("mf-vault-upload"));
  expect(await screen.findByText("Published storage text.")).toBeInTheDocument();
  expect(api.postVaultConsent).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("checkbox", { name: vaultCardBCopy.consentCheckbox }));
  fireEvent.click(screen.getByRole("button", { name: vaultCardBCopy.consentContinue }));
  await waitFor(() => expect(api.postVaultConsent).toHaveBeenCalledWith("vault_storing", "3"));
  expect(await screen.findByTestId("mf-vault-drop")).toBeInTheDocument();
});
it("accepts both published consents before enabling forwarding", async () => {
  vi.mocked(api.ensureVaultInbox).mockResolvedValue({ id: "i", address: "statements+invented@example.test", accepting: true, notify_attention: true, gmail_code: null, items: [] });
  render(<VaultScreen />); await screen.findByTestId("mf-vault-doc-row");
  fireEvent.click(screen.getByRole("button", { name: "Set up" }));
  expect(await screen.findByText("Published storage text.")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("checkbox", { name: vaultCardBCopy.consentCheckbox }));
  fireEvent.click(screen.getByRole("button", { name: vaultCardBCopy.consentContinue }));
  expect(await screen.findByText("Published forwarding text.")).toBeInTheDocument();
  expect(api.ensureVaultInbox).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: vaultCardBCopy.consentContinue }));
  await waitFor(() => expect(api.postVaultConsent).toHaveBeenCalledWith("vault_forwarding", "4"));
  expect(await screen.findByTestId("mf-vault-fwd-address")).toHaveTextContent("statements+invented@example.test");
});
it("flag off makes no forwarding calls or entry points", async () => {
  state.scope.flags.vault_forwarding = false;
  render(<VaultScreen />); await screen.findByTestId("mf-vault-doc-row");
  expect(api.getVaultInbox).not.toHaveBeenCalled();
  expect(screen.queryByText("Forwarding address")).toBeNull();
});

it("offers consent before settings even when the newly allocated address is active", async () => {
  vi.mocked(api.getVaultInbox).mockResolvedValue({ id: "i", address: "statements+invented@example.test", accepting: true, notify_attention: true, gmail_code: null, items: [] });
  render(<VaultScreen />); await screen.findByTestId("mf-vault-doc-row");
  fireEvent.click(screen.getByRole("button", { name: "Change" }));
  expect(await screen.findByText("Published storage text.")).toBeInTheDocument();
});
it("offers a held CAS import and open request banner using server state", async () => {
  vi.mocked(api.listOpenVaultRequests).mockResolvedValue([{ id: "r", member_id: "m", registrar: "cams", folio_ids: ["f"], period_from: null, period_to: null, requested_at: "2026-12-02T00:00:00Z", closed_at: null, status: "overdue" }]);
  vi.mocked(api.getVaultInbox).mockResolvedValue({ id: "i", address: "statements+invented@example.test", accepting: true, notify_attention: true, gmail_code: null, items: [{ id: "held", received_at: "2026-12-03T00:00:00Z", sender_domain: "camsonline.com", sender_masked: "c•••@camsonline.com", subject: "Invented CAS", attachment_name: "CAS.pdf", outcome: "cas_not_kept", document_id: null, held_until: "2099-01-01T00:00:00Z", dismissed_at: null }] });
  const file = new File(["cas"], "CAS.pdf"); vi.mocked(api.getHeldCasFile).mockResolvedValue(file);
  render(<VaultScreen />);
  expect(await screen.findByTestId("mf-vault-request-banner")).toHaveTextContent("CAMS");
  fireEvent.click(screen.getByTestId("mf-vault-cas-import"));
  await waitFor(() => expect(state.pending).toHaveBeenCalledWith(file));
  expect(state.openImport).toHaveBeenCalledWith("m");
});

it("keeps a rejected consent on screen without enabling forwarding", async () => {
  vi.mocked(api.postVaultConsent).mockRejectedValueOnce(new Error("stale version"));
  render(<VaultScreen />); await screen.findByTestId("mf-vault-doc-row");
  fireEvent.click(screen.getByRole("button", { name: "Set up" }));
  await screen.findByText("Published storage text.");
  fireEvent.click(screen.getByRole("checkbox", { name: vaultCardBCopy.consentCheckbox }));
  fireEvent.click(screen.getByRole("button", { name: vaultCardBCopy.consentContinue }));
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  expect(screen.getByText("Published storage text.")).toBeInTheDocument();
  expect(api.ensureVaultInbox).not.toHaveBeenCalled();
});

it("uses a password prompt without guessing the owner or registrar of a held item", async () => {
  vi.mocked(api.getVaultInbox).mockResolvedValue({ id: "i", address: "statements+invented@example.test", accepting: true, notify_attention: true, gmail_code: null, items: [{ id: "locked", received_at: "2026-12-03T00:00:00Z", sender_domain: "camsonline.com", sender_masked: "c•••@camsonline.com", subject: "Statement", attachment_name: "Locked.pdf", outcome: "needs_password", document_id: null, held_until: "2099-01-01T00:00:00Z", dismissed_at: null }] });
  render(<VaultScreen />); await screen.findByTestId("mf-vault-doc-row");
  fireEvent.click(screen.getByRole("button", { name: "Needs password" }));
  expect(screen.getByText(vaultCardBCopy.passwordHint)).toBeInTheDocument();
  expect(screen.queryByText(/KFintech SOA/)).toBeNull();
});
it("does not put fixture people or funds into a live overdue request", async () => {
  vi.mocked(api.listOpenVaultRequests).mockResolvedValue([{ id: "r", member_id: "m", registrar: "cams", folio_ids: [], period_from: null, period_to: null, requested_at: "2026-12-02T00:00:00Z", closed_at: null, status: "overdue" }]);
  render(<VaultScreen />);
  fireEvent.click(within(await screen.findByTestId("mf-vault-request-banner")).getByRole("button", { name: "View" }));
  expect(screen.queryByText(/Zeta Liquid|Asha|kfintech.com/)).toBeNull();
});

it("asks which family member to request statements for instead of silently choosing the first", async () => {
  const previous = { ...state.scope, members: state.scope.members };
  Object.assign(state.scope, { memberId: null, viewMode: "aggregate", members: [{ id: "m", name: "Rahul" }, { id: "p", name: "Priya" }] });
  vi.mocked(api.getVaultRequestPlan).mockResolvedValue({ member_id: "p", groups: [] });
  try {
    render(<VaultScreen />); await screen.findByTestId("mf-vault-doc-row");
    fireEvent.click(screen.getByTestId("mf-vault-get-statements"));
    fireEvent.click(screen.getByText("Request from the registrar"));
    fireEvent.click(await screen.findByRole("button", { name: "Priya" }));
    await waitFor(() => expect(api.getVaultRequestPlan).toHaveBeenCalledWith("p", undefined));
  } finally { Object.assign(state.scope, previous); }
});
it("shows exactly one \"Data as on\" bar: the frame's, not a second one from the page", async () => {
  render(<VaultScreen />); await screen.findByTestId("mf-vault-doc-row");
  expect(screen.getAllByText(/Data as on/)).toHaveLength(1);
  expect(screen.getByTestId("mf-fr-asof-bar")).toHaveTextContent("Data as on");
});

it("vault_import_opens_member_chooser", async () => {
  const casItem = { id: "cas-1", received_at: "2026-12-03T00:00:00Z", sender_masked: "donotreply@camsonline.com", sender_domain: "camsonline.com", subject: "CAS", attachment_name: "cas.pdf", outcome: "cas_not_kept", held_until: "2099-01-01T00:00:00Z", dismissed_at: null, document_id: null };
  vi.mocked(api.getVaultInbox).mockResolvedValue({ id: "i", address: "statements+invented@example.test", accepting: true, notify_attention: true, gmail_code: null, items: [casItem] });
  vi.mocked(api.getHeldCasFile).mockResolvedValue(new File(["cas"], "cas.pdf", { type: "application/pdf" }));
  render(<VaultScreen />);
  fireEvent.click(await screen.findByTestId("mf-vault-cas-import"));
  await waitFor(() => expect(state.openImport).toHaveBeenCalledWith("m"));
});

it("17: hides Create again with today's data for mira_receipt documents", async () => {
  const receiptDoc = {
    id: "rec-1",
    kind: "report",
    title: "Mira working",
    member_id: "m",
    folio_masked: null,
    issuer: "Unifolio",
    period_label: null,
    report_kind: "mira_receipt",
    how_it_came: "created",
    added_on: "2026-12-30T00:00:00Z",
    status: "filed",
  };
  vi.mocked(api.listVaultDocuments).mockResolvedValue([receiptDoc]);
  render(<VaultScreen />);
  await screen.findByTestId("mf-vault-doc-row");
  fireEvent.click(screen.getByTestId("mf-rp-row-menu"));
  expect(screen.getByRole("menuitem", { name: "Download" })).toBeInTheDocument();
  expect(screen.queryByRole("menuitem", { name: "Create again with today's data" })).toBeNull();
});
