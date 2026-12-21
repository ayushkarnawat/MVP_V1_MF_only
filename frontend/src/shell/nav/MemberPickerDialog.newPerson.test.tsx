import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { members } from "@/features/profile-v2/fixtures/addMember";
import { noStatementsFresh } from "@/features/profile-v2/fixtures/noStatements";
import type { ScopeMember } from "../scope/scopeTypes";
import { MemberPickerDialog } from "./MemberPickerDialog";

const household: ScopeMember[] = [members[0], members[1], {
  id: noStatementsFresh.member.id, name: noStatementsFresh.member.name, profile: noStatementsFresh.member,
}];

function mount() {
  render(<MemberPickerDialog members={household} open onCancel={vi.fn()} onContinue={vi.fn()} />);
}

describe("MemberPickerDialog: new person", () => {
  it("picker_ends_with_the_add_a_new_person_row", () => {
    mount();
    const dialog = within(screen.getByRole("dialog", { name: "Whose data are you adding?" }));
    const row = dialog.getByRole("button", { name: /Add a new person/ });
    expect(within(row).getByText("Add a new person", { exact: true })).toBeInTheDocument();
    expect(within(row).getByText("Name and relation, then straight on to their statement", { exact: true })).toBeInTheDocument();
    const choices = dialog.getAllByRole("radio");
    expect(choices).toHaveLength(household.length);
    expect(choices[choices.length - 1].compareDocumentPosition(row) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(row).toHaveAttribute("data-clickable");
    expect(row).toHaveAttribute("data-effect", "open");
  });

  it("a_member_with_no_statements_reads_no_statements_yet_in_the_picker", () => {
    mount();
    const asha = screen.getByRole("radio", { name: /Asha Sharma/ });
    expect(within(asha).getByText("Mother · no statements yet", { exact: true })).toBeInTheDocument();
    expect(within(asha).queryByText(/statement up to/)).not.toBeInTheDocument();
  });
});
