import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { ActivityCard } from "./ActivityCard";
import { vaultFixtures } from "../fixtures/vaultFixtures";
it.each(["activity", "inbox"] as const)("VX/03 and VF/06: %s outcomes and approved subtitle", state => {
  render(<ActivityCard items={vaultFixtures[state].activity} />);
  expect(screen.getByText("What arrived at your forwarding address, and what happened to it.")).toBeInTheDocument();
  expect(screen.getAllByTestId("mf-vault-activity-row").map(row => row.getAttribute("data-outcome"))).toEqual(vaultFixtures[state].activity.map(item => item.outcome));
  expect(screen.queryByText(/connected email/i)).not.toBeInTheDocument();
});
