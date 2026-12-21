import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { GetStatementsDialog } from "./GetStatementsDialog";
import { vaultChoiceFixtures } from "../fixtures/vaultFixtures";
import { expectInteractivity } from "../testing";

it.each([true, false])("VS/01, VR/01: R3 and R1 now; only flagged R2 automatically (%s)", forwarding_enabled => {
  const onChoose = vi.fn();
  const { container } = render(<GetStatementsDialog data={{ ...vaultChoiceFixtures.choose, forwarding_enabled }} onChoose={onChoose} />);
  const dialog = screen.getByTestId("mf-vault-choice");
  expect(dialog).toHaveAttribute("role", "dialog");
  expect(within(dialog).getByText("Get them now")).toBeInTheDocument();
  const options = screen.getAllByTestId("mf-vault-choice-option");
  expect(options.map(option => option.getAttribute("data-route"))).toEqual(forwarding_enabled ? ["R3", "R1", "R2"] : ["R3", "R1"]);
  expect(screen.queryByText(/Connect your email|R4|one, both or neither/)).not.toBeInTheDocument();
  expect(screen.queryByText("Keep them coming automatically") !== null).toBe(forwarding_enabled);
  for (const option of options) {
    fireEvent.click(option);
    expect(onChoose).toHaveBeenLastCalledWith(option.getAttribute("data-route"), undefined);
  }
  expectInteractivity(container);
});
it("VS/08: keeps the chosen folio when requesting its SOA", () => {
  const onChoose = vi.fn();
  render(<GetStatementsDialog data={vaultChoiceFixtures.oneFolio} onChoose={onChoose} />);
  expect(screen.getByText("Get the SOA for Echo ELSS ••••1094")).toBeInTheDocument();
  fireEvent.click(screen.getAllByTestId("mf-vault-choice-option").find(option => option.getAttribute("data-route") === "R1")!);
  expect(onChoose).toHaveBeenCalledWith("R1", "folio-1094");
});
