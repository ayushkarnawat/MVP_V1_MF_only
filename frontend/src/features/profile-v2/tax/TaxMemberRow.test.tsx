import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { TaxMemberRow } from "./TaxMemberRow";
import { taxInfoSharma } from "./taxInfoFixtures";

afterEach(cleanup);
it("offers exactly the rule-table old-regime slabs, including zero and not set", () => {
  render(<TaxMemberRow member={structuredClone(taxInfoSharma.members[2])} choices={taxInfoSharma.choices} onChange={vi.fn()} />);
  const slab = screen.getByTestId("mf-ti-slab");
  // The closed control carries the Slab prefix; options retain the exact choice text.
  expect(slab).toHaveTextContent("Slab: Not set");
  if (slab.tagName !== "SELECT") fireEvent.click(slab);
  const options = within(slab.tagName === "SELECT" ? slab : screen.getByRole("listbox")).getAllByRole("option");
  expect(options.map(option => option.textContent?.trim())).toEqual(["Not set", "0%", "5%", "20%", "30%"]);
  const regimes = screen.getAllByTestId("mf-ti-regime");
  expect(regimes).toHaveLength(2);
  expect(screen.getByRole("button", { name: "Old regime" })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByRole("button", { name: "New regime" })).toHaveAttribute("aria-pressed", "false");
});

it("offers the five income bands and both residency choices from Task 9", () => {
  render(<TaxMemberRow member={structuredClone(taxInfoSharma.members[0])} choices={taxInfoSharma.choices} onChange={vi.fn()} />);
  const band = within(screen.getByTestId("mf-ti-band"));
  for (const label of ["Up to ₹50 lakh", "₹50 lakh to ₹1 crore", "₹1 crore to ₹2 crore", "₹2 crore to ₹5 crore", "Above ₹5 crore"]) {
    expect(band.getByRole("option", { name: label })).toBeInTheDocument();
  }
  const residency = within(screen.getByTestId("mf-ti-residency"));
  expect(residency.getByRole("option", { name: "Resident" })).toBeInTheDocument();
  expect(residency.getByRole("option", { name: "NRI" })).toBeInTheDocument();
});
