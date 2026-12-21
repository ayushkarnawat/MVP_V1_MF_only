import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { FundSnapshotBlock } from "./FundSnapshotBlock";
import { ALPHA_NOTE } from "./fixtures";
afterEach(cleanup);
it("renders the captured state 2 snapshot and the supplied later change without recomputing money", () => {
  render(<FundSnapshotBlock snapshot={ALPHA_NOTE.snapshots!} />);
  const block = screen.getByTestId("mf-02-fund-block");
  for (const text of ["SNAPSHOT WHEN WRITTEN · 02 JUL 2026", "Captured automatically", "NAV", "₹512.40", "Your value", "₹9,43,800", "Units", "1,842.315", "Since then", "NAV +19.1%"]) expect(block).toHaveTextContent(text);
});
