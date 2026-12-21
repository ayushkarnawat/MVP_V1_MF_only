import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { SourceCards } from "./SourceCards";
import { vaultFixtures } from "../fixtures/vaultFixtures";
it("05/01: two source cards; no Connected email or Email sync", () => {
  render(<SourceCards data={vaultFixtures.all} />);
  expect(screen.getAllByTestId("mf-vault-source-card")).toHaveLength(2);
  expect(screen.getByText("Forwarding address")).toBeInTheDocument();
  expect(screen.getByText("Requests to registrars")).toBeInTheDocument();
  expect(screen.queryByText(/Connected email|Email sync/)).not.toBeInTheDocument();
});
it("hides forwarding when the account flag is off", () => {
  render(<SourceCards data={vaultFixtures.flagOff} />);
  expect(screen.queryByText("Forwarding address")).not.toBeInTheDocument();
  expect(screen.getAllByTestId("mf-vault-source-card")).toHaveLength(1);
});
