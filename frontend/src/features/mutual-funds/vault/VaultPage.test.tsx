import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { VaultPage } from "./VaultPage";
import { vaultFixtures } from "../fixtures/vaultFixtures";
import { vaultCopy } from "./vaultCopy";
import { expectInteractivity } from "../testing";

it.each(["all", "uploaded", "created", "by-folio"] as const)("05: exposes the %s view and toolbar", view => {
  const onUpload = vi.fn(), onGetStatements = vi.fn();
  const { container } = render(<VaultPage data={{ ...vaultFixtures.all, view }} onUpload={onUpload} onGetStatements={onGetStatements} />);
  expect(screen.getByTestId("mf-vault-page")).toBeInTheDocument();
  expect(screen.getByTestId("mf-vault-view")).toHaveAttribute("data-view", view);
  fireEvent.click(screen.getByTestId("mf-vault-upload"));
  fireEvent.click(screen.getByTestId("mf-vault-get-statements"));
  expect(onUpload).toHaveBeenCalledOnce();
  expect(onGetStatements).toHaveBeenCalledOnce();
  expect(screen.getByText(vaultCopy.standardLine)).toBeInTheDocument();
  // The frame owns the single "Data as on" bar; the page must not add a second one.
  expect(screen.queryByText(/Data as on/)).toBeNull();
  expectInteractivity(container);
});
it.each(["loading", "error", "empty"] as const)("renders approved %s copy", state => {
  const onRetry = vi.fn();
  render(<VaultPage data={vaultFixtures[state]} onRetry={onRetry} />);
  expect(screen.getByText(vaultCopy[state])).toBeInTheDocument();
  if (state === "error") {
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(onRetry).toHaveBeenCalledOnce();
  }
});
it("05/11: explains report creation from Export", () => {
  render(<VaultPage data={vaultFixtures.created} />);
  expect(screen.getByText("Reports saved to your Vault appear here. Make a new one from Export in the top bar.")).toBeInTheDocument();
});
it.each(["firstVisit", "casHelp"] as const)("05/03 and VX/01: %s keeps CAS outside Vault", state => {
  render(<VaultPage data={vaultFixtures[state]} />);
  expect(screen.getByTestId("mf-vault-looking-for-cas")).toHaveTextContent("Looking for your CAS?");
  expect(screen.queryByText("Connected email")).not.toBeInTheDocument();
});
