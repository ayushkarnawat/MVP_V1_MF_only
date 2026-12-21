import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { StatusChip } from "./StatusChip";

it.each([
  ["rough", "Rough"], ["gift", "Gift · since received"], ["estimated", "Estimated"],
  ["indicative", "Indicative"], ["lower_confidence", "Lower confidence"], ["since_received", "Since received"],
] as const)("StatusChip renders exact copy for %s", (kind, label) => {
  render(<StatusChip kind={kind} />);
  expect(screen.getByTestId("gx-status-chip").textContent).toBe(label);
});
