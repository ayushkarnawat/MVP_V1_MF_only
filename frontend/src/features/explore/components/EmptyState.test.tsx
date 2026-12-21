import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { EmptyState } from "./EmptyState";

describe("EmptyState", () => {
  it("renders supplied copy and an optional working action", () => {
    const onAction = vi.fn();
    render(<EmptyState title="See how this fund fits what you own" description="Add your statement to unlock overlap, shared stocks and which of your funds already hold them." actionLabel="Add your statement →" onAction={onAction} />);
    expect(screen.getByRole("heading", { name: "See how this fund fits what you own" })).toBeInTheDocument();
    expect(screen.getByText("Add your statement to unlock overlap, shared stocks and which of your funds already hold them.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Add your statement →" }));
    expect(onAction).toHaveBeenCalledOnce();
  });
  it("renders no inert action or invented copy", () => {
    render(<EmptyState title="Your funds" description="You do not hold any funds matching “nw flexi”." actionLabel="Add your statement →" />);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});
