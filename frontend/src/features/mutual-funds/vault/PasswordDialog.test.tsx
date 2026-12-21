import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { PasswordDialog } from "./PasswordDialog";
import { vaultPasswordFixture } from "../fixtures/vaultFixtures";
import { vaultCardBCopy } from "./vaultCopy";
import { expectInteractivity } from "../testing";

it.each([false, true])("VX/04, VF/07: remember starts unticked; opt-in %s is submitted", async remember => {
  const onUnlock = vi.fn().mockResolvedValue(undefined);
  const { container } = render(<PasswordDialog data={vaultPasswordFixture} onUnlock={onUnlock} onSkip={vi.fn()} />);
  expect(screen.getByText("1 statement needs its password")).toBeInTheDocument();
  const checkbox = screen.getByRole("checkbox", { name: "Remember for Asha's KFintech statements" });
  expect(checkbox).not.toBeChecked();
  const input = screen.getByLabelText("PDF password");
  expect(input).toHaveAttribute("type", "password");
  expect(screen.getByTestId("mf-vault-unlock")).toBeDisabled();
  const password = crypto.randomUUID();
  fireEvent.change(input, { target: { value: password } });
  if (remember) fireEvent.click(checkbox);
  fireEvent.click(screen.getByTestId("mf-vault-unlock"));
  await vi.waitFor(() => expect(onUnlock).toHaveBeenCalledWith("locked-soa", { password, remember }));
  expectInteractivity(container);
});
it("wrong password shows approved copy; Skip never unlocks", () => {
  const onUnlock = vi.fn(), onSkip = vi.fn();
  render(<PasswordDialog data={vaultPasswordFixture} error="wrong_password" onUnlock={onUnlock} onSkip={onSkip} />);
  expect(screen.getByRole("alert")).toHaveTextContent(vaultCardBCopy.errors.wrong_password);
  fireEvent.click(screen.getByRole("button", { name: "Skip" }));
  expect(onSkip).toHaveBeenCalledOnce();
  expect(onUnlock).not.toHaveBeenCalled();
});
