import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { expect, it } from "vitest";
import { expectInteractivity } from "../testing";
import { ByFundTable } from "./ByFundTable";
import { fxByFund } from "./fixtures/byFundFixtures";

function Location() { const location = useLocation(); return <output aria-label="Current route">{location.pathname}{location.search}</output>; }

it("state 12: shows five rows and exact latest-disclosure copy, including the debt holdings", () => {
  const { container } = render(<MemoryRouter><ByFundTable xray={fxByFund} /></MemoryRouter>);
  expect(screen.getByText("Top Holdings by Fund")).toBeInTheDocument();
  expect(screen.getByText("From each fund’s latest monthly disclosure")).toBeInTheDocument();
  const table = screen.getByTestId("mf-hold-byfund-table");
  expect(within(table).getAllByRole("columnheader").map(cell => cell.textContent)).toEqual(["Fund", "Your value", "Top 3 holdings", "Holdings", "This month"]);
  const rows = screen.getAllByTestId("mf-hold-byfund-row");
  expect(rows).toHaveLength(5);
  const expected = [
    ["Alpha Flexi Cap", "₹11.25 L", "HDFC Bank 8.2% · ICICI Bank 5.9% · Infosys 5.1%", "64", "6 changes"],
    ["Beacon Large Cap", "₹8.60 L", "HDFC Bank 9.4% · Reliance 8.1% · ICICI Bank 7.0%", "32", "No changes"],
    ["Delta Short Duration", "₹6.10 L", "7.18% GOI 2033 11.2% · NABARD 2028 3.1%", "41", "Debt fund"],
    ["Crest Mid Cap", "₹5.40 L", "Persistent 2.8% · Cummins 1.9% · Max Healthcare 1.4%", "71", "7 changes"],
    ["Echo ELSS Tax Saver", "₹4.10 L", "Kotak Bank 3.6% · Sun Pharma 3.4% · Infosys 3.1%", "44", "Not in your top 3"],
  ];
  for (const [index, row] of rows.entries()) expect(within(row).getAllByRole("cell").map(cell => cell.textContent)).toEqual(expected[index]);
  expect(screen.getAllByTestId("mf-hold-byfund-changes-link")).toHaveLength(2);
  expectInteractivity(container);
});

it("a changes link opens X-Ray on the selected fund", () => {
  render(<MemoryRouter><ByFundTable xray={fxByFund} /><Location /></MemoryRouter>);
  const links = screen.getAllByTestId("mf-hold-byfund-changes-link");
  expect(links[0]).toHaveAttribute("href", "/portfolio/mutual-funds/holdings/x-ray?fund=alpha");
  fireEvent.click(screen.getByRole("link", { name: /7 changes/ }));
  expect(screen.getByLabelText("Current route")).toHaveTextContent("/portfolio/mutual-funds/holdings/x-ray?fund=crest");
});
