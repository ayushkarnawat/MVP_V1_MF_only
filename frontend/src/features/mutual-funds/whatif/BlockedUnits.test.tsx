import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { BlockedUnits } from "./BlockedUnits";
import { blockedUnits } from "../fixtures/whatIfFixtures";
it("03/5 explains all three blocked reasons and links to full-history upload", () => {
  render(<BlockedUnits blocked={blockedUnits.response.blocked} />);
  expect(screen.getAllByTestId("mf-wi-blocked-row")).toHaveLength(3);
  for (const text of ["Lock-in till 14 Mar 2027", "Purchase date unknown", "Pledged (lien)", "3-year ELSS lock-in, per instalment", "Shown only when MF Central data has it"]) expect(screen.getByText(text)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Upload a full-history statement" })).toHaveAttribute("href");
});
