import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { DeleteDialog } from "./DeleteDialog";
import { vaultDeleteFixtures } from "../fixtures/vaultFixtures";
import { expectInteractivity } from "../testing";

it("05/10: single delete confirms its document and permits cancellation", () => {
  const onDelete = vi.fn(), onClose = vi.fn();
  render(<DeleteDialog data={vaultDeleteFixtures.single} onDelete={onDelete} onClose={onClose} />);
  expect(screen.getByRole("dialog")).toHaveTextContent("Delete this document?");
  expect(screen.getByText('"SOA · Alpha Flexi Cap ••••2210 · Oct 2026" is removed from the vault and our storage. You can get it again from CAMS any time.')).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(onClose).toHaveBeenCalledOnce();
  expect(onDelete).not.toHaveBeenCalled();
});
it.each(["single", "bulk"] as const)("VX/08: %s confirmation sends exactly the selected ids", async state => {
  const onDelete = vi.fn().mockResolvedValue(undefined);
  const data = vaultDeleteFixtures[state];
  const { container } = render(<DeleteDialog data={data} onDelete={onDelete} onClose={vi.fn()} />);
  if (state === "bulk") {
    expect(screen.getByText("Delete 3 documents permanently?")).toBeInTheDocument();
    expect(screen.getByText("This can't be undone.")).toBeInTheDocument();
    for (const document of data.documents) expect(screen.getByText(document.label)).toBeInTheDocument();
  }
  expect(onDelete).not.toHaveBeenCalled();
  fireEvent.click(screen.getByTestId("mf-vault-delete-confirm"));
  await vi.waitFor(() => expect(onDelete).toHaveBeenCalledWith(data.documents.map(document => document.id)));
  expectInteractivity(container);
});
