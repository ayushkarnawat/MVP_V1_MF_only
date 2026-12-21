import { render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { XrayFundPanel } from "./XrayFundPanel";
import { fxEquityDefault, fxRenamedDemerged } from "./fixtures/xrayFixtures";
import { barWidthPct } from "./xrayLogic";
import type { FundXray } from "./xrayTypes";

function mount(xray: FundXray = fxEquityDefault) {
  return render(<XrayFundPanel fund={xray.funds[0]} thresholds={xray.thresholds} sectorFocus={false} onSectorFocusChange={vi.fn()} otherFunds={xray.funds.slice(1)} onSelectFund={vi.fn()} />);
}

it("shows summary, month ribbon, response-order rows and only highlighted sparks", () => {
  mount();
  expect(screen.getByText("Published 10 Nov 2026")).toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-summary")).toHaveTextContent("Added 2 stocks, exited 1. Biggest increase: Larsen & Toubro (+1.4%).");
  expect(screen.getByTestId("mf-xr-ribbon")).toHaveTextContent(/Compare.*Aug.*Sep.*Oct.*Nov/);
  expect(screen.getByTestId("mf-xr-change-table")).toBeInTheDocument();
  const rows = screen.getAllByTestId("mf-xr-change-row");
  expect(rows).toHaveLength(fxEquityDefault.funds[0].rows.length);
  for (const [index, row] of rows.entries()) {
    const expected = fxEquityDefault.funds[0].rows[index];
    expect(row).toHaveTextContent(expected.name);
    expect(within(row).queryByTestId("mf-xr-spark") !== null).toBe(expected.highlighted);
  }
  expect(screen.getByTestId("mf-xr-more-link")).toHaveTextContent("See all 64 holdings");
  expect(screen.getByText(/22 holdings moved less than 0.25%/)).toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-banner")).toHaveTextContent("Your Bharti Airtel exposure across your top 3 funds rose from 0.8% to 1.0% of your portfolio because of this change (your ₹11.25 L in Alpha × its 1.8% weight).");
});

it("bars use response order, direction, exact widths and a centre line", () => {
  mount();
  const bars = within(screen.getByTestId("mf-xr-bars")).getAllByTestId("mf-xr-bar");
  expect(bars).toHaveLength(6);
  for (const [index, bar] of bars.entries()) {
    const delta = fxEquityDefault.funds[0].bars[index].delta;
    expect(bar).toHaveAttribute("data-direction", delta.startsWith("-") ? "down" : "up");
    expect(bar).toHaveStyle({ width: `${barWidthPct(delta, 25)}%` });
    expect(bar.parentElement?.querySelector('[style*="left: 50%"]')).not.toBeNull();
  }
  expect(screen.getByText("Colours show direction only, not good or bad.")).toBeInTheDocument();
});

it("threshold copy follows the response instead of hard-coded mockup values", () => {
  mount({ ...fxEquityDefault, thresholds: { change_pct: "0.5", highlight_pct: "1.5", highlight_sector_pct: "3", exposure_pct: "0.2" } });
  expect(screen.getByText(/Shown when a weight moves 0.5% or more/)).toBeInTheDocument();
  expect(screen.getByText(/highlighted: 1.5% or more/)).toBeInTheDocument();
  expect(screen.getByText(/holdings moved less than 0.5%/)).toBeInTheDocument();
});

it("state 9: demerger links and rename notes are shown and absent from bars", () => {
  mount(fxRenamedDemerged);
  expect(screen.getByTestId("mf-xr-summary")).toHaveTextContent("Added 2 stocks, exited 1, plus one demerger and one rename (not counted as changes).");
  expect(screen.getByText("Demerged on 14 Oct 2026 into Orion Consumer and Orion Engineering. Not a manager decision.")).toBeInTheDocument();
  expect(screen.getAllByText("From the Orion Industries demerger")).toHaveLength(2);
  expect(screen.getByText("Was Zenith Foods. Same company, new name.")).toBeInTheDocument();
  expect(screen.getAllByText("Demerger")).toHaveLength(3);
  expect(screen.getByText("Renamed")).toBeInTheDocument();
  expect(screen.getByTestId("mf-xr-bars")).not.toHaveTextContent(/Orion|Zenith/);
});
