import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import * as fx from "../fixtures/synopsis";
import type { SynopsisBandFixture } from "../fixtures/synopsis";
import { SynopsisBand } from "./SynopsisBand";

function band(state: SynopsisBandFixture = fx.familyView) {
  return render(<MemoryRouter><SynopsisBand {...state} onRetry={vi.fn()} /></MemoryRouter>);
}
const text = (id: string, value: string) => expect(screen.getByTestId(id).textContent).toBe(value);
it("family_view_has_the_exact_zones_copy_and_test_ids", () => {
  band();
  expect(screen.getByTestId("mf-01-band")).toHaveAttribute("id", "overview-at-a-glance");
  for (const id of ["spread", "spread-funds", "spread-folios", "spread-houses", "mix", "mix-bar", "members", "big", "largest-name", "largest-pct", "houses", "stocks", "small", "ladder", "ladder-line", "small-count", "small-more"]) expect(screen.getByTestId(`mf-01-${id}`)).toBeInTheDocument();
  expect(screen.getAllByTestId("mf-01-new-chip")).toHaveLength(2);
  for (const [id, n] of [["mix-row", 4], ["members-row", 3], ["house-row", 3], ["stock-row", 3], ["small-item", 2], ["ladder-bar", 9]] as const) expect(screen.getAllByTestId(`mf-01-${id}`)).toHaveLength(n);
  for (const value of ["At a glance", "New", "Spread", "funds", "Counted once, even if in several folios", "folios", "Your accounts with fund houses", "fund houses", "The companies running them", "Mix", "Equity", "Debt", "Gold", "Others", "What your funds hold, by asset class", "Members", "Who holds how much of the family's money", "What's big", "Largest fund", "of your portfolio", "Top fund houses", "Top stocks", "What's small", "2%", "Each bar is one fund, largest first", "For information only"]) expect(screen.getAllByText(value, { exact: true }).length).toBeGreaterThan(0);
  text("mf-01-source", "From your CAS statements up to 31 Oct 2026");
  text("mf-01-spread-line", "78% in Direct plans · ₹42,000 in SIPs this month");
  text("mf-01-largest-name", "Alpha Flexi Cap Fund");
  text("mf-01-largest-pct", "23.1%");
  expect(screen.getByText("₹11.25 L · Rahul and Priya, 3 folios", { exact: true })).toBeInTheDocument();
  text("mf-01-coverage", "Through your funds · covers 92% of equity");
  expect(screen.getByText("3 funds under 2%", { exact: true })).toBeInTheDocument();
  expect(screen.getByText("· ₹1.94 L together, 4.0% of your portfolio", { exact: true })).toBeInTheDocument();
  expect(screen.getByText("· Rahul", { exact: true })).toBeInTheDocument();
  text("mf-01-small-more", "+1 more");
});
it("no_how_is_this_worked_out_control_exists", () => {
  band();
  expect(screen.queryByText(/how is this worked out/i)).not.toBeInTheDocument();
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
});
it("only_the_all_n_link_scrolls_to_overview-amc-allocation", () => {
  const target = document.createElement("div"); target.id = "overview-amc-allocation"; target.scrollIntoView = vi.fn(); document.body.append(target);
  band();
  const link = screen.getByTestId("mf-01-houses-all"); expect(link.textContent).toBe("All 6 ↓");
  fireEvent.click(link); expect(target.scrollIntoView).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByTestId("mf-01-small-more")); expect(screen.getByTestId("mf-01-panel")).toBeInTheDocument();
  expect(target.scrollIntoView).toHaveBeenCalledOnce(); target.remove();
});
it("holdings_link_goes_to_the_holdings_tab", () => { band(); expect(screen.getByTestId("mf-01-holdings-link")).toHaveAttribute("href", "/portfolio/mutual-funds/holdings"); expect(screen.getByTestId("mf-01-holdings-link").textContent).toBe("Holdings →"); });
it("allocation_link_goes_to_the_allocation_tab", () => { band(); expect(screen.getByTestId("mf-01-mix-link")).toHaveAttribute("href", "/portfolio/mutual-funds/allocation"); expect(screen.getByTestId("mf-01-mix-link").textContent).toBe("Allocation →"); });
it("mix_has_no_gold_row_when_gold_is_zero", () => { band(fx.onePriya); expect(screen.getAllByTestId("mf-01-mix-row")).toHaveLength(2); expect(within(screen.getByTestId("mf-01-mix")).queryByText("Gold", { exact: true })).not.toBeInTheDocument(); });
it("members_zone_is_titled_Share_of_the_family_in_a_member_view_and_fades_the_others", () => {
  band(fx.onePriya);
  expect(screen.getByText("Share of the family", { exact: true })).toBeInTheDocument();
  expect(screen.getByText("Priya holds 31% of the family's mutual funds", { exact: true })).toBeInTheDocument();
  const rows = screen.getAllByTestId("mf-01-members-row");
  for (const row of rows) if (!row.textContent?.includes("Priya")) expect(row).toHaveStyle({ opacity: "0.55" });
  const segments = screen.getByTestId("mf-01-members").querySelectorAll("i");
  expect(segments).toHaveLength(3); expect(segments[0]).toHaveStyle({ opacity: "0.25" }); expect(segments[2]).toHaveStyle({ opacity: "0.25" });
  text("mf-01-largest-pct", "33.0%"); expect(screen.getByText("of Priya's portfolio", { exact: true })).toBeInTheDocument(); expect(screen.getByText("₹4.97 L · 1 folio", { exact: true })).toBeInTheDocument();
});
it.each([["mixed", fx.casAndMfCentral, "Rahul and Asha: CAS up to 31 Oct · Priya: MF Central, 28 Nov"], ["mfcentral", fx.priyaMfCentralOnly, "From MF Central, fetched 28 Nov 2026"]] as const)("source_state_%s", (_, fixture, expected) => { band(fixture); text("mf-01-source", expected); });
it("amber_stale_line_is_absent_when_nobody_is_outdated", () => { band(); expect(screen.queryByTestId("mf-01-stale")).not.toBeInTheDocument(); });
it("stale_asha_uses_their_and_has_an_update_action", () => {
  band(fx.staleAsha);
  expect(within(screen.getByTestId("mf-01-stale")).getByText("Asha's data is 57 days old", { exact: true })).toBeInTheDocument();
  expect(screen.getByText("(statement up to 29 Sep 2026), so their part of these numbers may be out of date.", { exact: true })).toBeInTheDocument();
  text("mf-01-stale-action", "Update Asha's data →");
});
it("low_coverage_is_amber_and_names_the_unpublished_funds", () => { band(fx.lowCoverage); text("mf-01-coverage", "Covers only 61% of equity this month: 3 funds have not published their holdings yet"); });
it("none_line_names_rahuls_smallest_fund", () => { band(fx.noSmallRahul); expect(screen.getByText("None of Rahul's 6 funds is under 2%.", { exact: true })).toBeInTheDocument(); expect(screen.getByText("Smallest: Echo ELSS Tax Saver Fund, 3.1%", { exact: true })).toBeInTheDocument(); expect(screen.getByTestId("mf-01-small-none")).toBeInTheDocument(); });
it("single_fund_asha_has_singular_copy_and_no_top_stocks", () => {
  band(fx.singleFundAsha);
  for (const value of ["fund", "folio", "fund house", "Held in 1 folio", "100% in Direct plans · no SIPs running", "Your only fund", "₹5.34 L · all of Asha's mutual funds", "A liquid fund holds short-term money-market papers, not shares, so there are no top stocks to show. Fund house: Zeta Mutual Fund.", "With one fund, nothing is under 2%."]) expect(screen.getByText(value, { exact: true })).toBeInTheDocument();
  expect(screen.queryByTestId("mf-01-stocks")).not.toBeInTheDocument();
});
it("loading_renders_the_skeleton_shape_not_the_band", () => { band(fx.loading); expect(screen.getByTestId("mf-01-skeleton")).toHaveAttribute("role", "status"); expect(screen.getByRole("status", { name: "Loading portfolio at a glance" })).toBeInTheDocument(); expect(screen.getByTestId("mf-01-skeleton").querySelectorAll(".sk").length).toBeGreaterThanOrEqual(5); expect(screen.queryByTestId("mf-01-band")).not.toBeInTheDocument(); });
it("a_failed_synopsis_hides_the_band_and_leaves_the_page_untouched", () => { render(<MemoryRouter><p>Existing overview</p><SynopsisBand {...fx.familyView} status="error" data={null} onRetry={vi.fn()} /></MemoryRouter>); expect(screen.getByText("Existing overview")).toBeInTheDocument(); expect(screen.queryByTestId("mf-01-band")).not.toBeInTheDocument(); expect(screen.queryByRole("alert")).not.toBeInTheDocument(); });
it("bottom_of_page_keeps_the_band_identical", () => { band(fx.bottomOfPage); text("mf-01-largest-name", "Alpha Flexi Cap Fund"); });
