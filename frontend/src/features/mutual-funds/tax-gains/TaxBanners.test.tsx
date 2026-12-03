import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { TaxBanners } from "./TaxBanners";
import { createReportHint, report, slabNotSet, taxRuleMissing, unknownDates, unknownDatesMfcOn } from "../fixtures/taxGainsFixtures";
it("names the fund whose tax is unavailable and removes the message when resolved", () => {
  const { rerender } = render(<TaxBanners {...taxRuleMissing} />);
  expect(screen.getByTestId("mf-tg-unavailable-banner")).toHaveTextContent("Beacon Large Cap: We can't work out tax for this fund yet.");
  rerender(<TaxBanners {...report} />);
  expect(screen.queryByTestId("mf-tg-unavailable-banner")).not.toBeInTheDocument();
});
it.each([unknownDates, unknownDatesMfcOn])("07/2 explains unknown dates; offers MF Central only when enabled", fixture => {
  render(<TaxBanners {...fixture} />);
  expect(screen.getByTestId("mf-tg-unknown-banner")).toHaveTextContent("1 sale can't be counted yet.");
  expect(screen.getByTestId("mf-tg-unknown-banner")).toHaveTextContent("Upload an older statement that covers the purchase.");
  expect(screen.queryByText("Fetch since inception") !== null).toBe(fixture.mfcentral);
  expect(screen.queryByText("enter the date and cost")).toBeNull();
});
it("07/3 explains slab-based taxation and RX/3 explains the full report", () => {
  const { rerender } = render(<TaxBanners {...slabNotSet} />);
  expect(screen.getByTestId("mf-tg-slab-banner")).toHaveTextContent("Debt fund gains are taxed at your income-tax slab.");
  rerender(<TaxBanners {...createReportHint} />);
  expect(screen.getByTestId("mf-tg-hint")).toHaveTextContent("Create report makes the full Capital Gains & Tax Report with the lot-wise schedule. It is kept in Vault › Reports.");
});
it("uses approved plural copy for multiple unknown sales", () => {
  const data = structuredClone(unknownDates.data); const part = data.parts.find(p => p.unknown.length)!;
  part.unknown.push({ ...part.unknown[0], id: "unknown-2" });
  render(<TaxBanners {...unknownDates} data={data} />);
  expect(screen.getByTestId("mf-tg-unknown-banner")).toHaveTextContent("2 sales can't be counted yet.");
});
