import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  duplicateWarning, emptyDialog, filledDialog, otherNeedsLabel, successFlagOff, successFlagOn,
} from "@/features/profile-v2/fixtures/addMember";
import { AddMemberDialog } from "./AddMemberDialog";
import { addMemberCopy } from "./addMemberCopy";

function mount(state = emptyDialog, carryOn = false) {
  const handlers = {
    onCreate: vi.fn(async () => state.createdMember),
    onCreated: vi.fn(), onAddStatement: vi.fn(), onFetchMfCentral: vi.fn(), onLater: vi.fn(), onClose: vi.fn(),
  };
  render(<AddMemberDialog
    isOpen existingNames={state.existingNames} mfCentralOn={state.mfCentralOn}
    firstNameFor={(name: string) => name.trim().split(/\s+/)[0]}
    carryOn={carryOn} {...handlers}
  />);
  return handlers;
}

function fill(state = filledDialog) {
  fireEvent.change(screen.getByTestId("mf-a-name"), { target: { value: state.name } });
  const chip = screen.getAllByTestId("mf-a-rel-chip").find(node => node.dataset.value === state.relationship);
  if (!chip) throw new Error("Missing relationship chip");
  fireEvent.click(chip);
}

async function create(state = successFlagOff) {
  const handlers = mount(state);
  fill(state);
  fireEvent.click(screen.getByTestId("mf-a-submit"));
  await screen.findByTestId("mf-a-success");
  return handlers;
}

describe("AddMemberDialog", () => {
  it("shows_every_string_of_the_empty_state_verbatim", () => {
    mount();
    const dialog = screen.getByRole("dialog", { name: "Add family member" });
    expect(dialog).toBe(screen.getByTestId("mf-a-dialog"));
    expect(dialog).toHaveAttribute("aria-modal", "true");
    for (const text of [
      "Add family member", "Track their investments alongside yours. You can add their statement now or later.",
      "Full name", "Relationship to you", "Spouse", "Child", "Parent", "Sibling", "Other", "Cancel", "Add member",
      "No PAN or contact details needed now. We match this person automatically when their statement arrives.",
    ]) expect(within(dialog).getByText(text, { exact: true })).toBeInTheDocument();
    expect(screen.getByPlaceholderText("e.g. Arjun Sharma")).toBe(screen.getByTestId("mf-a-name"));
    expect(screen.getByLabelText("Full name")).toBe(screen.getByTestId("mf-a-name"));
    expect(screen.getByTestId("mf-a-banner")).toHaveTextContent(addMemberCopy.banner);
    expect(screen.getAllByTestId("mf-a-rel-chip").map(node => node.dataset.value))
      .toEqual(["spouse", "child", "parent", "sibling", "other"]);
    for (const button of within(dialog).getAllByRole("button")) {
      expect(button).toHaveAttribute("data-clickable");
      expect(button.getAttribute("data-effect")).toMatch(/^(open|close|submit|navigate)$/);
    }
    expect(screen.queryByTestId("mf-a-other-label")).not.toBeInTheDocument();
  });

  it("add_member_is_disabled_until_name_and_relationship", () => {
    mount();
    const submit = screen.getByTestId("mf-a-submit");
    expect(submit).toBeDisabled();
    fireEvent.change(screen.getByTestId("mf-a-name"), { target: { value: filledDialog.name } });
    expect(submit).toBeDisabled();
    fill();
    expect(submit).toBeEnabled();
    fireEvent.change(screen.getByTestId("mf-a-name"), { target: { value: "   " } });
    expect(submit).toBeDisabled();
  });

  it("name_in_focus_on_open", () => {
    mount();
    expect(screen.getByTestId("mf-a-name")).toHaveFocus();
  });

  it("a_matching_name_shows_the_warning_and_the_primary_button_reads_Add_anyway_and_still_submits", async () => {
    const handlers = mount(duplicateWarning);
    fill(duplicateWarning);
    expect(screen.getByTestId("mf-a-name-warn")).toHaveTextContent(
      "A member called Priya Sharma already exists. Add anyway only if this is a different person.",
    );
    fireEvent.change(screen.getByTestId("mf-a-other-label"), { target: { value: "Cousin" } });
    expect(screen.getByTestId("mf-a-submit")).toHaveTextContent(/^Add anyway$/);
    fireEvent.click(screen.getByTestId("mf-a-submit"));
    await waitFor(() => expect(handlers.onCreate).toHaveBeenCalledWith("Priya Sharma", "other", "Cousin"));
  });

  it("other_requires_a_label_and_shows_the_error_text", async () => {
    const handlers = mount(otherNeedsLabel);
    fill(otherNeedsLabel);
    expect(screen.getByLabelText("Describe the relationship")).toBe(screen.getByTestId("mf-a-other-label"));
    expect(screen.getByPlaceholderText("e.g. Cousin")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("mf-a-submit"));
    expect(await screen.findByTestId("mf-a-other-error")).toHaveTextContent(
      "Enter a relationship so we can label this member.",
    );
    expect(screen.getByTestId("mf-a-other-label")).toHaveAttribute("aria-invalid", "true");
    expect(handlers.onCreate).not.toHaveBeenCalled();
  });

  it("success_step_lists_add_statement_then_later_and_no_mf_central_row_when_the_flag_is_off", async () => {
    const handlers = await create();
    const success = screen.getByTestId("mf-a-success");
    for (const text of [
      "Asha is now in your family",
      "Add their statement now so their funds count in the family totals. It takes about 5 minutes.",
      "Add Asha's statement", "Request a CAS from CAMS, or upload one you already have",
      "You can also do this later from Profile › Family Members.", "Later",
    ]) expect(within(success).getByText(text, { exact: true })).toBeInTheDocument();
    const add = screen.getByTestId("mf-am-success-add");
    const later = screen.getByTestId("mf-am-success-later");
    expect(add.compareDocumentPosition(later) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.queryByTestId("mf-am-success-mfc")).not.toBeInTheDocument();
    expect(screen.queryByText(/MF Central/)).not.toBeInTheDocument();
    fireEvent.click(add);
    expect(handlers.onAddStatement).toHaveBeenCalledWith(successFlagOff.createdMember.id);
  });

  it("success_step_shows_the_mf_central_row_when_the_flag_is_on", async () => {
    const handlers = await create(successFlagOn);
    expect(screen.getByText("Fetch from MF Central", { exact: true })).toBeInTheDocument();
    expect(screen.getByText("Needs Asha's PAN and the mobile or email on their folios · one OTP", { exact: true })).toBeInTheDocument();
    expect(screen.queryByText("Shown only when MF Central is live")).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId("mf-am-success-mfc"));
    expect(handlers.onFetchMfCentral).toHaveBeenCalledWith(successFlagOn.createdMember.id);
  });

  it("carry_on_mode_skips_the_success_step_and_calls_onCreated", async () => {
    const handlers = mount(filledDialog, true);
    fill();
    fireEvent.click(screen.getByTestId("mf-a-submit"));
    await waitFor(() => expect(handlers.onCreated).toHaveBeenCalledWith(filledDialog.createdMember));
    expect(handlers.onCreate).toHaveBeenCalled();
    expect(screen.queryByTestId("mf-a-success")).not.toBeInTheDocument();
  });

  it("escape_closes", () => {
    const handlers = mount();
    fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });
    expect(handlers.onClose).toHaveBeenCalledOnce();
  });

  it("no_pan_field_exists", () => {
    mount();
    expect(screen.queryByRole("textbox", { name: /pan/i })).not.toBeInTheDocument();
    expect(document.querySelector('input[name*="pan" i]')).toBeNull();
  });

  it("cancel_closes", () => {
    const handlers = mount();
    fireEvent.click(screen.getByTestId("mf-a-cancel"));
    expect(handlers.onClose).toHaveBeenCalledOnce();
  });

  it("later_calls_onLater", async () => {
    const handlers = await create();
    fireEvent.click(screen.getByTestId("mf-am-success-later"));
    expect(handlers.onLater).toHaveBeenCalledOnce();
  });
});
