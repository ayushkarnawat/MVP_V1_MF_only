import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { HowStatementsReachYou } from "./HowStatementsReachYou";
import { vaultWaysFixtures } from "../fixtures/vaultFixtures";
import { expectInteractivity } from "../testing";

it.each([true, false])("VS/09: R3 and R1 always; forwarding only when flagged (%s)", forwarding_enabled => {
  const onRequest = vi.fn(), onManageForwarding = vi.fn();
  const { container } = render(<HowStatementsReachYou data={{ ...vaultWaysFixtures.forwardingOn, forwarding_enabled }} onRequest={onRequest} onManageForwarding={onManageForwarding} />);
  expect(screen.getByText("How statements reach you")).toBeInTheDocument();
  expect(screen.getByText("Use any mix. Turning one off keeps the documents already filed.")).toBeInTheDocument();
  expect(screen.getAllByTestId("mf-vault-way")).toHaveLength(forwarding_enabled ? 3 : 2);
  expect(screen.getByText("Always available")).toBeInTheDocument();
  expect(screen.queryByText(/Connected email|Email sync|R4/i)).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "New request" }));
  expect(onRequest).toHaveBeenCalledOnce();
  if (forwarding_enabled) {
    fireEvent.click(screen.getByRole("button", { name: "Manage" }));
    expect(onManageForwarding).toHaveBeenCalledOnce();
  } else expect(screen.queryByText("Forwarding address")).not.toBeInTheDocument();
  expectInteractivity(container);
});
