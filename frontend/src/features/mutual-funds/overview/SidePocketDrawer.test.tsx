import { render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { debtSegregation } from "../fixtures/debtHoldings";
import { SidePocketDrawer } from "./SidePocketDrawer";

// HT/03 has five financial rows; Task 8's "six rows" has no sixth label or value.
it("shows the mockup rows and the two explanation lines", () => {
  render(<SidePocketDrawer open onClose={vi.fn()} schemeName="Franklin India Short Term Income Plan"
    segregation={debtSegregation()} />);
  const drawer = within(screen.getByTestId("debt-pocket-drawer"));
  expect(drawer.getByRole("heading", { name: "Side pocket: how the cost was split" })).toBeInTheDocument();
  expect(drawer.getByText("Franklin India Short Term Income Plan · segregated 24 Apr 2020")).toBeInTheDocument();
  expect(drawer.getByText("When a fund moves a bad bond into a side pocket, your units are split in two. Your original cost is split between them by their prices on that day.")).toBeInTheDocument();
  const rows = drawer.getAllByTestId("debt-pocket-row");
  expect(rows).toHaveLength(5);
  for (const [index, label] of ["Original cost", "Main fund NAV on 24 Apr 2020", "Side pocket NAV on 24 Apr 2020",
    "Cost kept by main fund (85%)", "Cost moved to side pocket (15%)"].entries()) {
    expect(rows[index]).toHaveTextContent(label);
  }
  for (const [index, amount] of ["₹2,50,000", "₹38.12", "₹6.73", "₹2,12,486.06", "₹37,513.94"].entries()) {
    expect(rows[index]).toHaveTextContent(amount);
  }
  expect(drawer.getByText("Holding period for both starts on your original purchase date. Recoveries paid from the side pocket are shown as redemptions.")).toBeInTheDocument();
  expect(drawer.getByText("The method follows section 49(2AG) of the Income-tax Act.")).toBeInTheDocument();
});
