import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { formatNav } from "@/features/individual-fund/fundFormat";
import { formatDate } from "../exploreFormat";
import { exploreCopy as copy } from "../exploreCopy";
import overview from "../fixtures/overview.json";
import { FundFactsBand } from "./FundFactsBand";

it("shows public fund facts with their own dates and no personal holdings", () => {
  render(<FundFactsBand facts={overview.facts} asOf={overview.as_of} />);
  const band = screen.getByTestId("ex-fund-facts");
  for (const label of [copy.fund.nav, copy.fund.size, copy.fund.cost, copy.fund.return3y]) expect(band).toHaveTextContent(label);
  expect(band).toHaveTextContent(formatNav(overview.facts.nav));
  expect(band).toHaveTextContent(formatDate(overview.facts.nav_date));
  expect(band).toHaveTextContent(/0\.65%/);
  expect(band).toHaveTextContent(/26\.0%/);
  expect(band).toHaveTextContent(copy.fund.range);
  expect(band).toHaveTextContent(formatNav(overview.facts.low_52_week));
  expect(band).toHaveTextContent(formatNav(overview.facts.high_52_week));
  expect(screen.queryByTestId("tile-value")).not.toBeInTheDocument();
});
it("uses the too-new note when the three year return is missing", () => {
  render(<FundFactsBand facts={{ ...overview.facts, return_3y_pct: null, first_price_date: "2025-11-30" }} asOf={overview.as_of} />);
  expect(screen.getByTestId("ex-state-too-new")).toHaveTextContent(copy.states.tooNew.replace("{years}", "1"));
});
it("prints the fund size in crore from a lakh value", () => {
  const { unmount } = render(<FundFactsBand facts={overview.facts} asOf={overview.as_of} />);
  expect(screen.getAllByTestId("ex-fund-tile-value")[1]).toHaveTextContent("₹12 Cr");
  unmount();
  render(<FundFactsBand facts={{ ...overview.facts, size: "9812000" }} asOf={overview.as_of} />);
  expect(screen.getAllByTestId("ex-fund-tile-value")[1]).toHaveTextContent("₹98,120 Cr");
});
it("uses the plural too-new note for two years", () => {
  render(<FundFactsBand facts={{ ...overview.facts, return_3y_pct: null, first_price_date: "2024-11-30" }} asOf={overview.as_of} />);
  expect(screen.getByTestId("ex-state-too-new")).toHaveTextContent(copy.states.tooNewPlural.replace("{years}", "2"));
});
it("dates the band by the newest price, never by the day of the visit", () => {
  const { unmount } = render(<FundFactsBand facts={{ ...overview.facts, nav_date: "2026-12-18" }} asOf="2026-12-22" />);
  const band = screen.getByTestId("ex-fund-facts");
  expect(band).toHaveTextContent(formatDate("2026-12-18"));
  expect(band).not.toHaveTextContent(formatDate("2026-12-22"));
  unmount();
  render(<FundFactsBand facts={{ ...overview.facts, nav: null, nav_date: null }} asOf="2026-12-22" />);
  expect(screen.getByTestId("ex-fund-facts")).not.toHaveTextContent(formatDate("2026-12-22"));
});
it("says which month the fund size belongs to, and nothing for an older server", () => {
  const { unmount } = render(<FundFactsBand facts={{ ...overview.facts, size_date: "2026-09-30" }} asOf={overview.as_of} />);
  expect(screen.getAllByTestId("ex-fund-tile")[1]).toHaveTextContent("as on September 2026");
  unmount();
  render(<FundFactsBand facts={{ ...overview.facts, size_date: undefined }} asOf={overview.as_of} />);
  expect(screen.getAllByTestId("ex-fund-tile")[1]).not.toHaveTextContent("as on");
});
