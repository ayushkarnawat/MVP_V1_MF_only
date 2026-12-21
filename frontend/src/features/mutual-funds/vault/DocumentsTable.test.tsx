import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { DocumentsTable } from "./DocumentsTable";
import { vaultFixtures } from "../fixtures/vaultFixtures";
it("05/01: masked rows, Forwarded source and all filter controls", () => {
  const onFiltersChange = vi.fn();
  render(<DocumentsTable documents={vaultFixtures.all.documents} filters={vaultFixtures.all.filters} onFiltersChange={onFiltersChange} />);
  expect(screen.getAllByTestId("mf-vault-doc-row")).toHaveLength(7);
  for (const field of ["member", "type", "fund", "year"]) expect(screen.getByTestId(`mf-vault-filter-${field}`)).toBeInTheDocument();
  expect(screen.getAllByText("Forwarded").length).toBeGreaterThan(0);
  expect(screen.queryByText("Email sync")).not.toBeInTheDocument();
  fireEvent.change(screen.getByTestId("mf-vault-search"), { target: { value: "Alpha" } });
  expect(onFiltersChange).toHaveBeenLastCalledWith({ ...vaultFixtures.all.filters, q: "Alpha" });
});
