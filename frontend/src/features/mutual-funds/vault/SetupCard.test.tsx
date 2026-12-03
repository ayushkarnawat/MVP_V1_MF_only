import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { SetupCard } from "./SetupCard";
import { vaultFixtures } from "../fixtures/vaultFixtures";
it("VS/06: done, current and todo steps", () => {
  render(<SetupCard setup={vaultFixtures.setup.setup} />);
  expect(screen.getAllByTestId("mf-vault-setup-step").map(step => step.getAttribute("data-state"))).toEqual(["done", "current", "todo"]);
  for (const text of ["Upload what you have", "Request what is missing", "Make it automatic"]) expect(screen.getByText(text)).toBeInTheDocument();
});
it("VS/07: completion banner", () => {
  render(<SetupCard setup={vaultFixtures.setupDone.setup} />);
  expect(screen.getByTestId("mf-vault-setup-done")).toHaveTextContent("Statements are set up.");
  expect(screen.getByText("New ones arrive by forwarding; requests close by themselves.")).toBeInTheDocument();
});
