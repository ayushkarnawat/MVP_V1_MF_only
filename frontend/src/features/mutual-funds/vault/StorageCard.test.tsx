import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { StorageCard } from "./StorageCard";
import { vaultFixtures } from "../fixtures/vaultFixtures";
it("VX/07: 462 MB of 500 MB; segment widths from server bytes", () => {
  const storage = vaultFixtures.storage.storage!;
  render(<StorageCard storage={storage} />);
  const card = screen.getByTestId("mf-vault-storage");
  expect(card).toHaveTextContent("462 MB of 500 MB");
  expect(screen.getByText("Your vault is 92% full")).toBeInTheDocument();
  const segments = card.querySelectorAll<HTMLElement>("[data-bucket]");
  expect([...segments].map(segment => segment.style.width)).toEqual(["60.2%", "24.2%", "8%"]);
  expect(screen.getAllByTestId("mf-vault-free-tile")).toHaveLength(3);
});
it("uses changed server bytes instead of fixed mockup widths", () => {
  const storage = vaultFixtures.storage.storage!;
  const { container } = render(<StorageCard storage={{ ...storage, limit_bytes: 1000000000 }} />);
  expect(container.querySelector<HTMLElement>('[data-bucket="statements"]')?.style.width).toBe("30.1%");
});

it("connects the full-storage and cleanup entry points", () => {
  const onReview = vi.fn(); render(<StorageCard storage={vaultFixtures.storage.storage!} onReview={onReview} />);
  fireEvent.click(screen.getByRole("button", { name: "Free up space" }));
  expect(onReview).toHaveBeenCalledWith();
  fireEvent.click(screen.getAllByRole("button", { name: "Review" })[0]);
  expect(onReview).toHaveBeenLastCalledWith("photos");
});
