import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { RequestStatusBanner } from "./RequestStatusBanner";
import { vaultFixtures } from "../fixtures/vaultFixtures";
it.each([["waiting", "Waiting for CAMS"], ["overdue", "Not arrived yet from CAMS"], ["arrived", "2 statements arrived from CAMS"]] as const)("VR: %s request", (state, title) => {
  render(<RequestStatusBanner request={vaultFixtures[state].request!} />);
  expect(screen.getByTestId("mf-vault-request-banner")).toHaveTextContent(title);
});
it("VX/03: Import it hands the held file to import", async () => {
  const file = new File(["synthetic"], "CAS_Rahul_Oct2026.pdf", { type: "application/pdf" });
  const getHeldFile = vi.fn().mockResolvedValue(file), setPendingImportFile = vi.fn(), navigateToImport = vi.fn();
  render(<RequestStatusBanner cas={vaultFixtures.cas.cas!} getHeldFile={getHeldFile} setPendingImportFile={setPendingImportFile} navigateToImport={navigateToImport} />);
  expect(screen.getByTestId("mf-vault-cas-banner")).toHaveTextContent("A CAS arrived from CAMS");
  fireEvent.click(screen.getByTestId("mf-vault-cas-import"));
  await vi.waitFor(() => expect(navigateToImport).toHaveBeenCalledOnce());
  expect(getHeldFile).toHaveBeenCalledWith("held-cas");
  expect(setPendingImportFile).toHaveBeenCalledWith(file);
  expect(setPendingImportFile.mock.invocationCallOrder[0]).toBeLessThan(navigateToImport.mock.invocationCallOrder[0]);
});
