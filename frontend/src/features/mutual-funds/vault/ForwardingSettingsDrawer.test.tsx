import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ForwardingSettingsDrawer } from "./ForwardingSettingsDrawer";
import { vaultForwardingSettingsFixture } from "../fixtures/vaultFixtures";
import { expectInteractivity } from "../testing";
it("VF/08 updates accepting and attention settings independently and rotates the address", async () => {
  const onUpdate = vi.fn().mockResolvedValue(vaultForwardingSettingsFixture);
  const rotated = { ...vaultForwardingSettingsFixture, address: "statements+newtoken@in.unifolio.example" };
  const onRotate = vi.fn().mockResolvedValue(rotated);
  const { container } = render(<ForwardingSettingsDrawer data={vaultForwardingSettingsFixture} onUpdate={onUpdate} onRotate={onRotate} onClose={vi.fn()} />);
  expect(screen.getByTestId("mf-vault-fwd-address")).toHaveTextContent(vaultForwardingSettingsFixture.address);
  expect(screen.getByTestId("mf-vault-fwd-accepting")).toHaveAttribute("aria-checked", "true");
  fireEvent.click(screen.getByTestId("mf-vault-fwd-accepting")); expect(onUpdate).toHaveBeenCalledWith({ accepting: false });
  fireEvent.click(screen.getByRole("switch", { name: "Email me when a statement needs attention" })); expect(onUpdate).toHaveBeenCalledWith({ notify_attention: false });
  fireEvent.click(screen.getByTestId("mf-vault-fwd-change")); await vi.waitFor(() => expect(onRotate).toHaveBeenCalledOnce());
  await vi.waitFor(() => expect(screen.getByTestId("mf-vault-fwd-address")).toHaveTextContent(rotated.address)); expectInteractivity(container);
});
