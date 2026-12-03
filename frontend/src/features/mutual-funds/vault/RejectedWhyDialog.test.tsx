import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { RejectedWhyDialog } from "./RejectedWhyDialog";
import { vaultRejectedFixture } from "../fixtures/vaultFixtures";
import { vaultCardCCopy } from "./vaultCopy";
import { expectInteractivity } from "../testing";

it("VX/05: shows rejection facts and the three failed checks", () => {
  const onClose = vi.fn();
  const { container } = render(<RejectedWhyDialog data={vaultRejectedFixture} onClose={onClose} />);
  expect(screen.getByRole("dialog")).toHaveTextContent("Why was this rejected?");
  expect(screen.getByText("An email reached your vault address on 24 Nov. We deleted it without opening its attachment.")).toBeInTheDocument();
  for (const text of [vaultRejectedFixture.sender, vaultRejectedFixture.attachment, ...vaultCardCCopy.checks, vaultCardCCopy.rejectedHelp]) expect(screen.getByText(text)).toBeInTheDocument();
  expect(screen.getAllByTestId("mf-vault-why-check").map(check => check.getAttribute("data-passed"))).toEqual(["false", "false", "false"]);
  fireEvent.click(screen.getByRole("button", { name: "OK" }));
  expect(onClose).toHaveBeenCalledOnce();
  expectInteractivity(container);
});
it("check results come from server facts rather than the example outcome", () => {
  render(<RejectedWhyDialog data={{ ...vaultRejectedFixture, checks: [true, true, false] }} onClose={vi.fn()} />);
  expect(screen.getAllByTestId("mf-vault-why-check").map(check => check.getAttribute("data-passed"))).toEqual(["true", "true", "false"]);
});
