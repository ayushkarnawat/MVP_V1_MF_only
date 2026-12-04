import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { debtClosedFunds } from "../fixtures/debtHoldings";
import { ClosedHoldings } from "./ClosedHoldings";

it("lists matured plans with payout, gain and XIRR", () => {
  render(<ClosedHoldings funds={debtClosedFunds()} />);
  const toggle = screen.getByRole("button", { name: /Closed holdings/ });
  expect(toggle).toHaveTextContent("1");
  expect(toggle).toHaveAttribute("aria-expanded", "false");
  fireEvent.click(toggle);
  expect(toggle).toHaveAttribute("aria-expanded", "true");
  const row = within(screen.getByTestId("debt-closed-row"));
  expect(row.getByText("Gamma FMP Series 288")).toBeInTheDocument();
  expect(row.getByText("Matured 18 Jun 2026")).toBeInTheDocument();
  expect(row.getByText("Paid out ₹5,61,240 · gain +₹61,240 · XIRR 7.3%")).toBeInTheDocument();
});
