import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { HouseholdMember } from "@/features/auth/types";
import { TestScopeProvider } from "@/shell/testing";
import { flagOn, noStatementsDay7, noStatementsFresh } from "../fixtures/noStatements";
import { MemberCard } from "./MemberCard";

beforeEach(() => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date(noStatementsFresh.now));
});
afterEach(() => vi.useRealTimers());

function mount(member: HouseholdMember = noStatementsFresh.member, flag = false) {
  const openImport = vi.fn();
  const additions = { flagOn: flag, onAddStatement: openImport };
  const view = render(<TestScopeProvider openImport={openImport}>
    <MemberCard member={member} tone={2} deleteFundsDisabled={false}
      onEdit={vi.fn()} onChangeInAccountInfo={vi.fn()} onDeleteMember={vi.fn()} onDeleteFunds={vi.fn()}
      {...additions} />
  </TestScopeProvider>);
  return { openImport, ...view };
}

describe("MemberCard: no statements", () => {
  it("chip_and_added_label_show_only_when_has_statements_is_false", () => {
    const fresh = mount();
    expect(screen.getByTestId("mf-am-chip")).toHaveTextContent(/^No statements yet$/);
    expect(screen.getByTestId("mf-am-added-label")).toHaveTextContent(/^Added just now$/);
    expect(screen.queryByTestId("mf-am-row-mfc")).not.toBeInTheDocument();
    fresh.unmount();
    mount(noStatementsDay7.member, flagOn.flagOn);
    expect(screen.getByTestId("mf-am-added-label")).toHaveTextContent(/^Added 7 days ago$/);
    expect(screen.getByTestId("mf-am-row-mfc")).toHaveTextContent(/^MF Central$/);
  });

  it("no_chip_for_a_member_with_statements", () => {
    const withStatements = mount({ ...noStatementsFresh.member, has_statements: true });
    expect(screen.queryByTestId("mf-am-chip")).not.toBeInTheDocument();
    expect(screen.queryByTestId("mf-am-added-label")).not.toBeInTheDocument();
    withStatements.unmount();
    mount({ ...noStatementsFresh.member, has_statements: undefined });
    expect(screen.queryByTestId("mf-am-chip")).not.toBeInTheDocument();
    expect(screen.queryByTestId("mf-am-added-label")).not.toBeInTheDocument();
  });

  it("add_statement_button_calls_openImport_with_the_member_id", () => {
    const { openImport } = mount();
    const add = screen.getByTestId("mf-am-row-add");
    expect(add).toHaveAccessibleName("Add Asha's statement");
    expect(add).toHaveAttribute("data-clickable");
    expect(add).toHaveAttribute("data-effect", "navigate");
    fireEvent.click(add);
    expect(openImport).toHaveBeenCalledWith(noStatementsFresh.member.id);
    expect(openImport).toHaveBeenCalledOnce();
  });

  it("no_rupee_text_in_the_card", () => {
    mount();
    expect(screen.getByTestId("member-card").textContent).not.toMatch(/₹|\bINR\b|\bRs\.?\s*\d/);
  });
});
