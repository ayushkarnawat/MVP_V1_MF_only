import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { UploadDrawer } from "./UploadDrawer";
import { vaultFixtures, vaultUploadFixtures } from "../fixtures/vaultFixtures";
import { vaultCardBCopy } from "./vaultCopy";
import type { UploadDrawerProps, VaultUploadError } from "./vaultTypes";
import { expectInteractivity } from "../testing";

function props(data = vaultUploadFixtures.drop): UploadDrawerProps {
  return { data, members: vaultFixtures.all.members,
    onRead: vi.fn().mockResolvedValue(vaultUploadFixtures.read.files[0]), onSave: vi.fn().mockResolvedValue(undefined),
    onConsent: vi.fn().mockResolvedValue(undefined), onRequestMissing: vi.fn(), setPendingImportFile: vi.fn(), navigateToImport: vi.fn() };
}
function drop(name = "CAMS_SOA_2210_Oct26.pdf") {
  const file = new File(["synthetic"], name, { type: "application/pdf" });
  fireEvent.drop(screen.getByTestId("mf-vault-drop"), { dataTransfer: { files: [file] } });
  return file;
}
it("VS/02, 05/05: accepts dropped files and exposes document fields after reading", async () => {
  const input = props();
  const { container } = render(<UploadDrawer {...input} />);
  expect(screen.getByText(vaultCardBCopy.fileLimits)).toBeInTheDocument();
  expect(screen.getByTestId("mf-vault-save")).toBeDisabled();
  const file = drop();
  await vi.waitFor(() => expect(input.onRead).toHaveBeenCalledWith(file));
  expect(await screen.findByTestId("mf-vault-file")).toHaveAttribute("data-result", "read");
  for (const field of ["type", "member", "fund", "period"]) expect(screen.getByTestId(`mf-vault-field-${field}`)).toBeInTheDocument();
  expectInteractivity(container);
});
it("05/06: saving carries the actual file, attribution and remember=false", async () => {
  const input = props();
  render(<UploadDrawer {...input} />);
  const file = drop();
  await screen.findByTestId("mf-vault-file");
  fireEvent.click(screen.getByTestId("mf-vault-save"));
  await vi.waitFor(() => expect(input.onSave).toHaveBeenCalledOnce());
  expect(input.onSave).toHaveBeenCalledWith([expect.objectContaining({ file, kind: "soa", member_id: "rahul", folio_id: "folio-2210", remember: false })]);
});
it("05/07: remembered passwords are off by default", () => {
  render(<UploadDrawer {...props(vaultUploadFixtures.locked)} />);
  expect(screen.getByText("KFin_SOA_4471.pdf is password-protected")).toBeInTheDocument();
  expect(screen.getByTestId("mf-vault-password")).toHaveAttribute("type", "password");
  expect(screen.getByTestId("mf-vault-remember")).not.toBeChecked();
  expect(screen.getByLabelText(vaultCardBCopy.remember)).toBe(screen.getByTestId("mf-vault-remember"));
  expect(screen.getByTestId("mf-vault-save")).toBeDisabled();
});
it("05/08: unreadable photo can be assigned as Other document", () => {
  render(<UploadDrawer {...props(vaultUploadFixtures.unreadable)} />);
  expect(screen.getByText("We couldn't read Photo_0312.jpg.")).toBeInTheDocument();
  expect(screen.getByText(vaultCardBCopy.unreadableHelp)).toBeInTheDocument();
  expect(screen.getByTestId("mf-vault-file")).toHaveAttribute("data-result", "unreadable");
  expect(screen.getByTestId("mf-vault-field-type")).toHaveValue("other");
  expect(screen.getByTestId("mf-vault-save")).toBeDisabled();
});
it("VX/02: CAS import hands off the original file; only SOA can be saved", async () => {
  const input = props();
  input.onRead = vi.fn().mockResolvedValueOnce(vaultUploadFixtures.read.files[0]).mockResolvedValueOnce(vaultUploadFixtures.mixedCas.files[1]);
  render(<UploadDrawer {...input} />);
  const soa = drop();
  await screen.findByTestId("mf-vault-file");
  const cas = drop("CAS_Rahul_Oct2026.pdf");
  expect(await screen.findByText("This is a CAS (consolidated statement).")).toBeInTheDocument();
  expect(screen.getByTestId("mf-vault-save")).toHaveTextContent("Save 1 document");
  fireEvent.click(screen.getByTestId("mf-vault-import-instead"));
  expect(input.setPendingImportFile).toHaveBeenCalledWith(cas);
  expect(input.navigateToImport).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByTestId("mf-vault-save"));
  await vi.waitFor(() => expect(input.onSave).toHaveBeenCalledOnce());
  expect(input.onSave).toHaveBeenCalledWith([expect.objectContaining({ file: soa, kind: "soa" })]);
});
it("consent gates upload until the checked agreement is recorded", async () => {
  const input = props(vaultUploadFixtures.consent);
  render(<UploadDrawer {...input} />);
  expect(screen.getByText(vaultCardBCopy.consentHeading)).toBeInTheDocument();
  for (const point of vaultCardBCopy.consentPoints) expect(screen.getByText(point)).toBeInTheDocument();
  expect(screen.getByText('Removing a family member removes their documents. Copies in system backups expire with the backups.')).toBeInTheDocument();
  const checkbox = screen.getByRole("checkbox", { name: vaultCardBCopy.consentCheckbox });
  const agree = screen.getByRole("button", { name: vaultCardBCopy.consentContinue });
  expect(checkbox).not.toBeChecked();
  expect(agree).toBeDisabled();
  expect(screen.getByTestId("mf-vault-save")).toBeDisabled();
  fireEvent.click(checkbox);
  fireEvent.click(agree);
  await vi.waitFor(() => expect(input.onConsent).toHaveBeenCalledWith("vault_storing"));
  expect(input.onSave).not.toHaveBeenCalled();
});
it.each(["wrong_password", "too_large", "storage_full", "duplicate", "upload_failed"] as VaultUploadError[])("shows the approved %s error", error => {
  render(<UploadDrawer {...props({ ...vaultUploadFixtures.read, error })} />);
  expect(screen.getByRole("alert")).toHaveTextContent(vaultCardBCopy.errors[error]);
});
it("VS/03: filed statements expose the two missing folios", () => {
  const input = props(vaultUploadFixtures.gaps);
  render(<UploadDrawer {...input} />);
  expect(screen.getByText("3 statements filed")).toBeInTheDocument();
  expect(screen.getByTestId("mf-vault-gaps")).toHaveTextContent("2 folios still have no SOA:");
  fireEvent.click(screen.getByRole("button", { name: "Request the 2 missing" }));
  expect(input.onRequestMissing).toHaveBeenCalledWith(["folio-8841", "folio-1094"]);
});

it("reads a locked file with its password before saving, and hands a discovered CAS to import", async () => {
  const input = props();
  vi.mocked(input.onRead).mockResolvedValueOnce({ ...vaultUploadFixtures.locked.files[0], member_id: null }).mockResolvedValueOnce({ ...vaultUploadFixtures.mixedCas.files[1], result: "cas" });
  render(<UploadDrawer {...input} />);
  const file = drop("locked.pdf"); await screen.findByTestId("mf-vault-password");
  fireEvent.change(screen.getByTestId("mf-vault-password"), { target: { value: "synthetic" } });
  fireEvent.click(screen.getByTestId("mf-vault-save"));
  await vi.waitFor(() => expect(input.onRead).toHaveBeenLastCalledWith(file, "synthetic"));
  expect(await screen.findByText("This is a CAS (consolidated statement).")).toBeInTheDocument();
  expect(input.onSave).not.toHaveBeenCalled();
  fireEvent.click(screen.getByTestId("mf-vault-import-instead"));
  expect(input.setPendingImportFile).toHaveBeenCalledWith(file);
});

it("submits editable period dates with the server's field names", async () => {
  const input = props(); render(<UploadDrawer {...input} />);
  drop(); await screen.findByTestId("mf-vault-file");
  fireEvent.change(screen.getByTestId("mf-vault-period-from"), { target: { value: "2026-01-01" } });
  fireEvent.change(screen.getByTestId("mf-vault-period-to"), { target: { value: "2026-10-31" } });
  fireEvent.click(screen.getByTestId("mf-vault-save"));
  await vi.waitFor(() => expect(input.onSave).toHaveBeenCalledWith([expect.objectContaining({ period_from: "2026-01-01", period_to: "2026-10-31" })]));
});
