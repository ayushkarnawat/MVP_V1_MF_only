import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { WhoseIsThisDialog } from "./WhoseIsThisDialog";
import { vaultOwnerFixtures } from "../fixtures/vaultFixtures";
import { expectInteractivity } from "../testing";
import { vaultCardBCopy } from "./vaultCopy";

it("VX/06: explains forwarding attribution without displaying PAN digits", () => {
  render(<WhoseIsThisDialog data={vaultOwnerFixtures.addKavya} createMember={vi.fn()} assign={vi.fn()} onDelete={vi.fn()} />);
  expect(vaultCardBCopy.whoseStatementDetail).toBe("{file} came in at your forwarding address. The PAN in it doesn't belong to anyone in your family on Unifolio yet, and we don't know folio ••••{last 4}.");
  const detail = screen.getByText("SOA_Folio_6630.pdf came in at your forwarding address. The PAN in it doesn't belong to anyone in your family on Unifolio yet, and we don't know folio ••••6630.");
  expect(detail).toBeInTheDocument();
  expect(screen.getByRole("dialog").textContent).not.toMatch(/email sync|[A-Z]{5}\d{4}[A-Z]|•{5}\d{4}[A-Z]/);
});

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
