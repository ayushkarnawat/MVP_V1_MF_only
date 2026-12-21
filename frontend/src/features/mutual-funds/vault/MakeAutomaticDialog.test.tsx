import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { MakeAutomaticDialog } from "./MakeAutomaticDialog";
import { vaultAutomaticFixtures } from "../fixtures/vaultFixtures";
import { expectInteractivity } from "../testing";

it("VS/05: offers only forwarding and allows deferral", () => {
  const onSetUp = vi.fn(), onClose = vi.fn();
  const { container } = render(<MakeAutomaticDialog {...vaultAutomaticFixtures.forwardingOn} onSetUp={onSetUp} onClose={onClose} />);
  expect(screen.getByRole("dialog")).toHaveTextContent("Make it automatic?");
  expect(screen.getByText("Forwarding address")).toBeInTheDocument();
  expect(screen.queryByText(/Connect your email|Gmail or Outlook|Read-only/)).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Set up" }));
  expect(onSetUp).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByRole("button", { name: "Not now" }));
  expect(onClose).toHaveBeenCalledOnce();
  expectInteractivity(container);
});
it("flag off: no forwarding option", () => {
  render(<MakeAutomaticDialog {...vaultAutomaticFixtures.forwardingOff} onSetUp={vi.fn()} onClose={vi.fn()} />);
  expect(screen.queryByText("Forwarding address")).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Set up" })).not.toBeInTheDocument();
});
