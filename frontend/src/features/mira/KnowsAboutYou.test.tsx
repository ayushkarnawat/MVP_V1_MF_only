import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { KnowsAboutYou, type MemoryItem } from "./KnowsAboutYou";

const ITEMS: MemoryItem[] = [
  {
    id: "mem-1",
    label: "You are saving for Aarav’s college, 2032",
    sub: "From your Journal, 3 March 2024.",
    actions: [
      { label: "Right", do: { kind: "react", target: "memory", id: "mem-1", value: "right" } },
      { label: "Change", do: { kind: "react", target: "memory", id: "mem-1", value: "change" } },
      { label: "Forget", do: { kind: "react", target: "memory", id: "mem-1", value: "forget" } },
    ],
  },
  {
    id: "mem-2",
    label: "Falls worry you more than missing gains",
    sub: "My guess, from three chats. Is it right?",
    actions: [
      { label: "Yes", primary: true, do: { kind: "react", target: "memory", id: "mem-2", value: "yes" } },
      { label: "No", do: { kind: "react", target: "memory", id: "mem-2", value: "no" } },
    ],
  },
];

describe("Packet F3: KnowsAboutYou (k6)", () => {
  it("Right, Change, Forget act at once and can be undone from the toast", () => {
    const onReact = vi.fn();
    const onToast = vi.fn();
    render(
      <KnowsAboutYou
        items={ITEMS}
        footer="Stored on our server. Never used to sell you anything."
        onReact={onReact}
        onToast={onToast}
      />,
    );

    // Tap Forget on first item
    const forgetBtns = screen.getAllByRole("button", { name: "Forget" });
    fireEvent.click(forgetBtns[0]);

    expect(onReact).toHaveBeenCalledWith("mem-1", "forget");
    expect(screen.queryByText("You are saving for Aarav’s college, 2032")).not.toBeInTheDocument();
    expect(onToast).toHaveBeenCalledTimes(1);

    // Trigger Undo callback passed to toast
    const undoFn = onToast.mock.calls[0][1] as (() => void) | undefined;
    expect(undoFn).toBeTypeOf("function");
    undoFn?.();

    expect(screen.getByText("You are saving for Aarav’s college, 2032")).toBeInTheDocument();
  });

  it("Right acts at once and notifies toast", () => {
    const onReact = vi.fn();
    const onToast = vi.fn();
    render(
      <KnowsAboutYou
        items={ITEMS}
        footer="Stored on our server. Never used to sell you anything."
        onReact={onReact}
        onToast={onToast}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Right" }));
    expect(onReact).toHaveBeenCalledWith("mem-1", "right");
    expect(onToast).toHaveBeenCalledTimes(1);
  });
});
