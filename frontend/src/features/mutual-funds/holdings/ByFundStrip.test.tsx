import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { expect, it } from "vitest";
import { failedLoad, loaded, loadingLoad, expectInteractivity } from "../testing";
import { ByFundStrip } from "./ByFundStrip";
import { fxByFund } from "./fixtures/byFundFixtures";
import type { FundXray } from "../xray/xrayTypes";

function Location() { const location = useLocation(); return <output aria-label="Current route">{location.pathname}{location.search}</output>; }

it("state 12: shows exact strip text and Open X-Ray navigates to the X-Ray route", () => {
  const { container } = render(<MemoryRouter initialEntries={["/portfolio/mutual-funds/holdings"]}><ByFundStrip data={loaded(fxByFund)} /><Location /></MemoryRouter>);
  expect(screen.getByTestId("mf-hold-strip")).toHaveTextContent("November disclosures are in. Your top 3 funds made 14 changes; your Bharti Airtel exposure rose from 0.8% to 1.0%.");
  expect(screen.getByText("November disclosures are in.").closest("b, strong")).not.toBeNull();
  expect(screen.getByTestId("mf-hold-strip-open")).toHaveTextContent("Open X-Ray");
  fireEvent.click(screen.getByTestId("mf-hold-strip-open"));
  expect(screen.getByLabelText("Current route")).toHaveTextContent("/portfolio/mutual-funds/holdings/x-ray");
  expectInteractivity(container);
});

it("quietly hides the strip for loading, errors and no changes", () => {
  for (const data of [loadingLoad<FundXray>(), failedLoad<FundXray>(), loaded({ ...fxByFund, hero: { ...fxByFund.hero, changes_total: 0 } })]) {
    const { container, unmount } = render(<MemoryRouter><ByFundStrip data={data} /></MemoryRouter>);
    expect(container).toBeEmptyDOMElement();
    expect(screen.queryByTestId("mf-hold-strip")).not.toBeInTheDocument();
    unmount();
  }
});

it("percent_shows_max_two_decimals", () => {
  const longFrac = structuredClone(fxByFund);
  longFrac.hero.chips[0] = { ...longFrac.hero.chips[0], before: "9.4177", after: "10.1234" };
  render(<MemoryRouter><ByFundStrip data={loaded(longFrac)} /></MemoryRouter>);
  expect(screen.getByTestId("mf-hold-strip")).toHaveTextContent("9.42% to 10.12%");
});
