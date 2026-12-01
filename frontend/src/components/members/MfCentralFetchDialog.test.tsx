import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { flagOn } from "@/features/profile-v2/fixtures/noStatements";
import { MfCentralFetchDialog } from "./MfCentralFetchDialog";

const panValue = ["ABCDE", String(1234), "F"].join("");
const contact = "asha@example.test";

function mount() {
  const onClose = vi.fn();
  const onContinue = vi.fn();
  render(<MfCentralFetchDialog member={flagOn.member} firstName={flagOn.firstName}
    onClose={onClose} onContinue={onContinue} />);
  return { onClose, onContinue };
}

describe("MfCentralFetchDialog", () => {
  it("typing_a_pan_never_renders_it_back_unmasked", () => {
    mount();
    const dialog = screen.getByRole("dialog", { name: "Fetch Asha's data from MF Central" });
    expect(dialog).toBe(screen.getByTestId("mf-am-mfc"));
    expect(dialog).toHaveAttribute("aria-modal", "true");
    const input = screen.getByTestId("mf-am-mfc-pan") as HTMLInputElement;
    expect(screen.getByLabelText("Asha's PAN")).toBe(input);
    fireEvent.change(input, { target: { value: panValue } });
    expect(dialog.textContent?.includes(panValue)).toBe(false);
    expect(input.type === "password" || input.value !== panValue).toBe(true);
    for (const text of [
      "One OTP on MF Central's own screen. We never see the OTP.",
      "Needed because Asha has no statement yet, so we don't have their PAN. Saved encrypted, used only to match their folios.",
      "Where should MF Central send the OTP?", "Mobile", "Email",
      "Use the one registered on Asha's folios. MF Central accepts one of them, not both.",
      "Mobile linked to their folios", "If their folios use different numbers, fetch again with the other one.",
      "Each fetch uses one of our yearly MF Central requests, so a member can be fetched once a day.",
      "Cancel", "Continue to MF Central",
    ]) expect(within(dialog).getByText(text, { exact: true })).toBeInTheDocument();
    expect(screen.queryByText("Shown only when MF Central is live")).not.toBeInTheDocument();
    for (const button of within(dialog).getAllByRole("button")) {
      expect(button).toHaveAttribute("data-clickable");
      expect(button).toHaveAttribute("data-effect");
    }
  });

  it("channel_switch_swaps_the_contact_label", () => {
    const { onClose } = mount();
    expect(screen.getByLabelText("Mobile linked to their folios")).toBe(screen.getByTestId("mf-am-mfc-contact"));
    fireEvent.click(screen.getByTestId("mf-am-mfc-channel-email"));
    expect(screen.getByLabelText(/^Email/)).toBe(screen.getByTestId("mf-am-mfc-contact"));
    expect(screen.queryByLabelText("Mobile linked to their folios")).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId("mf-am-mfc-channel-mobile"));
    expect(screen.getByLabelText("Mobile linked to their folios")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("mf-am-mfc-cancel"));
    expect(onClose).toHaveBeenCalledOnce();
  });

  it("continue_disabled_until_pan_and_contact_are_present", () => {
    const { onContinue } = mount();
    const submit = screen.getByTestId("mf-am-mfc-continue");
    expect(submit).toBeDisabled();
    fireEvent.change(screen.getByTestId("mf-am-mfc-pan"), { target: { value: panValue } });
    expect(submit).toBeDisabled();
    fireEvent.click(screen.getByTestId("mf-am-mfc-channel-email"));
    fireEvent.change(screen.getByTestId("mf-am-mfc-contact"), { target: { value: contact } });
    expect(submit).toBeEnabled();
    fireEvent.click(submit);
    expect(onContinue).toHaveBeenCalledWith("email", contact, panValue);
    expect(onContinue).toHaveBeenCalledOnce();
  });

  it("the_component_file_has_no_color_literal", () => {
    const source = readFileSync(resolve("src/components/members/MfCentralFetchDialog.tsx"), "utf8");
    expect(source).not.toMatch(/#[0-9a-f]{3,8}\b|rgba?\(|hsla?\(/i);
  });
});
