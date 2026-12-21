import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { TaxTiles } from "./TaxTiles";
import { report, noSales, ratesMissing, surchargeNotIncluded } from "../fixtures/taxGainsFixtures";
it("shows the surcharge caveat beside the server's tax estimate only when supplied", () => {
  const { rerender } = render(<TaxTiles data={surchargeNotIncluded.data} />);
  expect(screen.getByTestId("mf-tg-surcharge-notice")).toHaveTextContent("Surcharge is not included.");
  expect(screen.getByTestId("mf-tg-tile-tax")).toHaveTextContent("₹16,780");
  rerender(<TaxTiles data={report.data} />);
  expect(screen.queryByTestId("mf-tg-surcharge-notice")).not.toBeInTheDocument();
});
it("07/1 shows server totals and explanatory subtitles", () => {
  render(<TaxTiles data={report.data} />);
  expect(screen.getByTestId("mf-tg-tile-tax")).toHaveTextContent("₹16,780");
  expect(screen.getByTestId("mf-tg-tile-st")).toHaveTextContent("₹42,300");
  expect(screen.getByTestId("mf-tg-tile-lt")).toHaveTextContent("₹1,86,400");
  expect(screen.getByTestId("mf-tg-tile-unrealised")).toHaveTextContent("₹10,35,910");
});
it("07/4 shows zero realised gains without implying zero unrealised gains", () => {
  render(<TaxTiles data={noSales.data} />);
  expect(screen.getByTestId("mf-tg-tile-st")).toHaveTextContent("₹0Nothing sold");
  expect(screen.getByTestId("mf-tg-tile-lt")).toHaveTextContent("₹1,25,000 exemption unused");
});
it("omits rate subtitles when tile rates are null", () => {
  render(<TaxTiles data={ratesMissing.data} />);
  expect(screen.getByTestId("mf-tg-tile-st")).not.toHaveTextContent("%");
  expect(screen.getByTestId("mf-tg-tile-tax")).not.toHaveTextContent("%");
});
