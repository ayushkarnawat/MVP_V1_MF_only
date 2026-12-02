import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ByFolioTable } from "./ByFolioTable";
import { vaultFixtures } from "../fixtures/vaultFixtures";
it("05/02: 4 have, 1 requested, 1 missing; Crest Requested 25 Nov + Request", () => {
  const onRequest = vi.fn();
  render(<ByFolioTable folios={vaultFixtures.byFolio.folios} counts={vaultFixtures.byFolio.counts} onRequest={onRequest} />);
  for (const text of ["4 have", "1 requested", "1 missing"]) expect(screen.getByText(text)).toBeInTheDocument();
  const rows = screen.getAllByTestId("mf-vault-folio-row");
  expect(rows).toHaveLength(6);
  const crest = rows.find(row => row.textContent?.includes("Crest Mid Cap"));
  expect(crest).toBeDefined();
  const row = within(crest!);
  expect(row.getByTestId("mf-vault-folio-status")).toHaveTextContent("Requested 25 Nov");
  fireEvent.click(row.getByTestId("mf-vault-folio-request"));
  expect(onRequest).toHaveBeenCalledWith("folio-5530");
});
