import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { APPROXIMATE_COPY } from "../../../lib/approximateCopy";
import { fixture } from "../fixtures";
import type { PortfolioSummaryResponse, PortfolioValueSeriesResponse } from "../types";
import { SummaryStrip } from "./SummaryStrip";

function show(flag: boolean | undefined) {
  const data = { ...fixture<PortfolioSummaryResponse>("summary_family"), has_opening_lot: flag };
  render(<SummaryStrip status="data" data={data} seriesStatus="data" series={fixture<PortfolioValueSeriesResponse>("series_family_30d")} onRetry={() => {}} onRetrySeries={() => {}} />);
}

describe("SummaryStrip opening-balance note (A5)", () => {
  it("shows the one approved wording when an opening lot is in the totals", () => {
    show(true);
    expect(screen.getByTestId("summary-opening-note")).toHaveTextContent(APPROXIMATE_COPY.note);
  });
  it("shows nothing when the flag is false or absent (old payloads)", () => {
    show(false);
    expect(screen.queryByTestId("summary-opening-note")).toBeNull();
  });
  it("shows nothing when the key is missing", () => {
    show(undefined);
    expect(screen.queryByTestId("summary-opening-note")).toBeNull();
  });
});
