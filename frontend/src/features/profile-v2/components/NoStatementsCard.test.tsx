import { fireEvent, render, screen, within } from "@testing-library/react";
import { useState } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { flagOn, noStatementsDay7, noStatementsFresh, snoozed } from "../fixtures/noStatements";
import { isSnoozed, snooze } from "../lib/noStatementsNudge";
import { NoStatementsCard } from "./NoStatementsCard";

beforeEach(() => localStorage.clear());

function mount(state = noStatementsFresh) {
  const onAdd = vi.fn();
  const onFetch = vi.fn();
  const onRemind = vi.fn();
  if (state.snoozedAt) snooze(state.member.id, new Date(state.snoozedAt));
  function Host({ now }: { now: Date }) {
    const [, refresh] = useState(0);
    if (isSnoozed(state.member.id, now)) return null;
    return <NoStatementsCard member={state.member} firstName={state.firstName} days={state.days}
      flagOn={state.flagOn} onAdd={onAdd} onFetch={onFetch} onRemind={() => {
        snooze(state.member.id, now);
        onRemind();
        refresh(value => value + 1);
      }} />;
  }
  const view = render(<Host now={new Date(state.now)} />);
  return { onAdd, onFetch, onRemind, advance: (now: Date) => view.rerender(<Host now={now} />) };
}

describe("NoStatementsCard", () => {
  it("shows_title_body_and_two_buttons_when_flag_off", () => {
    const { onAdd } = mount();
    const card = screen.getByTestId("mf-am-card");
    expect(within(card).getByRole("heading", { name: "Asha has no statements yet" })).toBeInTheDocument();
    expect(within(card).getByText("Until their statement is in, the family totals leave them out. It takes about 5 minutes: request it from CAMS, or upload one you already have.", { exact: true })).toBeInTheDocument();
    expect(within(card).getAllByRole("button").map(button => button.textContent?.trim()))
      .toEqual(["Add Asha's statement", "Remind me in 3 days"]);
    expect(screen.getByTestId("mf-am-card-note")).toHaveTextContent(
      'This card stays until Asha has a statement. "Remind me" hides it for 3 days; it can\'t be dismissed for good while they have no data.',
    );
    expect(screen.queryByTestId("mf-am-card-mfc")).not.toBeInTheDocument();
    expect(screen.queryByText(/MF Central/)).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId("mf-am-card-add"));
    expect(onAdd).toHaveBeenCalledOnce();
  });

  it("shows_the_mf_central_button_second_when_flag_on", () => {
    const { onFetch } = mount(flagOn);
    expect(within(screen.getByTestId("mf-am-card")).getAllByRole("button").map(button => button.textContent?.trim()))
      .toEqual(["Add Asha's statement", "Fetch from MF Central", "Remind me in 3 days"]);
    fireEvent.click(screen.getByTestId("mf-am-card-mfc"));
    expect(onFetch).toHaveBeenCalledOnce();
    expect(screen.queryByText("Shown only when MF Central is live")).not.toBeInTheDocument();
  });

  it("remind_me_snoozes_three_days_and_hides_the_card", () => {
    const { onRemind } = mount();
    fireEvent.click(screen.getByTestId("mf-am-card-remind"));
    expect(onRemind).toHaveBeenCalledOnce();
    expect(screen.queryByTestId("mf-am-card")).not.toBeInTheDocument();
    const now = new Date(noStatementsFresh.now).getTime();
    expect(isSnoozed(noStatementsFresh.member.id, new Date(now + 3 * 86400000 - 1000))).toBe(true);
    expect(isSnoozed(noStatementsFresh.member.id, new Date(now + 3 * 86400000))).toBe(false);
  });

  it("the_card_has_no_dismiss_control", () => {
    mount();
    const card = within(screen.getByTestId("mf-am-card"));
    expect(card.queryByRole("button", { name: /close|dismiss|don't show again|^x$/i })).not.toBeInTheDocument();
    expect(card.getAllByRole("button")).toHaveLength(2);
    for (const button of card.getAllByRole("button")) {
      expect(button).toHaveAttribute("data-clickable");
      expect(button).toHaveAttribute("data-effect");
    }
  });

  it("after_seven_days_the_second_title_and_footnote_show", () => {
    mount(noStatementsDay7);
    expect(screen.getByRole("heading", { name: "Asha still has no statements (added 7 days ago)" })).toBeInTheDocument();
    expect(screen.getByText("Their funds are missing from the family totals and every analytics page. We'll also list them in the monthly email on the 10th.", { exact: true })).toBeInTheDocument();
    expect(screen.getByTestId("mf-am-card-note")).toHaveTextContent("Reminders: once now in the app, then in the monthly email only.");
    expect(screen.queryByText("Asha has no statements yet")).not.toBeInTheDocument();
  });

  it("reappears_when_snooze_has_passed", () => {
    const { advance } = mount(snoozed);
    expect(screen.queryByTestId("mf-am-card")).not.toBeInTheDocument();
    advance(new Date(new Date(snoozed.now).getTime() + 3 * 86400000 - 1000));
    expect(screen.queryByTestId("mf-am-card")).not.toBeInTheDocument();
    advance(new Date(new Date(snoozed.now).getTime() + 3 * 86400000));
    expect(screen.getByTestId("mf-am-card")).toBeInTheDocument();
  });
});
