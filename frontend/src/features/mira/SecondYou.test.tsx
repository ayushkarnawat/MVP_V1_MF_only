import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { x1 } from "./fixtures/x1";
import * as miraApi from "./miraApi";
import { OppositeTurn, SecondYouSheet } from "./SecondYou";
import type { Row } from "./types";

beforeEach(() => {
  vi.restoreAllMocks();
});

describe("SecondYou", () => {
  it("Show all 14 lists every decision including good ones, and Remind me next time calls onDo", () => {
    const onDo = vi.fn();
    const allDecisions: Row[] = [
      { mark: "nn", mark_text: "−86k", label: "You stopped the SIP, April to September 2020", sub: "₹15,000 a month" },
      { mark: "ok", mark_text: "+18k", label: "Waited through January 2025 fall", sub: "Good decision" },
    ];

    render(
      <SecondYouSheet
        sheet={x1.sheet!}
        allDecisions={allDecisions}
        onDo={onDo}
        onClose={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Show all 14" }));
    expect(screen.getByText("Waited through January 2025 fall")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Remind me next time" }));
    expect(onDo).toHaveBeenCalledWith({ kind: "ask", text: "Remind me next time" });
  });

  it("You are both right sends the reaction and folds the turn to one line", () => {
    const spy = vi.spyOn(miraApi, "sendReaction").mockResolvedValue();

    render(
      <OppositeTurn turnId="t-x2" draftText="Hi Papa">
        {({ onBothRight, onWriteDraft }) => (
          <div>
            <button type="button" onClick={onWriteDraft}>
              Write to Papa
            </button>
            <button type="button" onClick={onBothRight}>
              You are both right
            </button>
          </div>
        )}
      </OppositeTurn>,
    );

    fireEvent.click(screen.getByRole("button", { name: "You are both right" }));
    expect(spy).toHaveBeenCalledWith({ target: "turn", id: "t-x2", value: "both_right" });
    expect(screen.getByText("Noted — you are both right.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Write to Papa" })).toBeNull();
  });

  it("Write to Papa shows a draft to copy and sends nothing", () => {
    const spy = vi.spyOn(miraApi, "sendReaction").mockResolvedValue();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    render(
      <OppositeTurn turnId="t-x2" draftText="Hi Papa, let us check our Bharat Bluechip trades.">
        {({ onWriteDraft }) => (
          <button type="button" onClick={onWriteDraft}>
            Write to Papa
          </button>
        )}
      </OppositeTurn>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Write to Papa" }));
    expect(screen.getByText("Draft to copy")).toBeInTheDocument();
    expect(screen.getByText("Hi Papa, let us check our Bharat Bluechip trades.")).toBeInTheDocument();
    expect(screen.getByText("Mira sends nothing. Paste this if you want to send it yourself.")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Copy" }));
    expect(writeText).toHaveBeenCalledWith("Hi Papa, let us check our Bharat Bluechip trades.");
    expect(screen.getByRole("button", { name: "Copied" })).toBeInTheDocument();
    expect(spy).not.toHaveBeenCalled();
  });
});
