import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { WhoseIsThisDialog } from "./WhoseIsThisDialog";
import { vaultOwnerFixtures } from "../fixtures/vaultFixtures";
import { expectInteractivity } from "../testing";

it("05/09: assigns only a selected household member", async () => {
  const assign = vi.fn().mockResolvedValue(undefined), createMember = vi.fn();
  const { container } = render(<WhoseIsThisDialog data={vaultOwnerFixtures.unmatched} createMember={createMember} assign={assign} onDelete={vi.fn()} />);
  expect(screen.getByRole("dialog")).toHaveTextContent("Whose document is this?");
  expect(screen.getAllByTestId("mf-vault-whose-member")).toHaveLength(3);
  expect(screen.getByTestId("mf-vault-add-member")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Save to Asha" }));
  await vi.waitFor(() => expect(assign).toHaveBeenCalledWith("unmatched-doc", "asha"));
  expect(createMember).not.toHaveBeenCalled();
  expectInteractivity(container);
});
it("VX/06: Add Kavya and save creates a household member then assigns the document", async () => {
  const createMember = vi.fn().mockResolvedValue({ id: "kavya" }), assign = vi.fn().mockResolvedValue(undefined);
  render(<WhoseIsThisDialog data={vaultOwnerFixtures.addKavya} createMember={createMember} assign={assign} onDelete={vi.fn()} />);
  expect(screen.getByText("Name read from the statement")).toBeInTheDocument();
  expect(screen.getByLabelText("Name")).toHaveValue("Kavya Sharma");
  fireEvent.click(screen.getByRole("button", { name: "Add Kavya and save" }));
  await vi.waitFor(() => expect(assign).toHaveBeenCalledWith("kavya-doc", "kavya"));
  expect(createMember).toHaveBeenCalledWith({ name: "Kavya Sharma", relationship: "daughter" });
  expect(createMember.mock.invocationCallOrder[0]).toBeLessThan(assign.mock.invocationCallOrder[0]);
});
it("Not ours deletes without assigning or creating a member", async () => {
  const onDelete = vi.fn().mockResolvedValue(undefined), assign = vi.fn(), createMember = vi.fn();
  render(<WhoseIsThisDialog data={vaultOwnerFixtures.unmatched} createMember={createMember} assign={assign} onDelete={onDelete} />);
  fireEvent.click(screen.getByTestId("mf-vault-not-ours"));
  await vi.waitFor(() => expect(onDelete).toHaveBeenCalledWith("unmatched-doc"));
  expect(assign).not.toHaveBeenCalled();
  expect(createMember).not.toHaveBeenCalled();
});
