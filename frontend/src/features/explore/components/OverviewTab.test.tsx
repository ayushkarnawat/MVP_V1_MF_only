import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import type { OverviewResult, SummaryResponse } from "../types";
import { formatRupees } from "../exploreFormat";
import { exploreCopy as copy } from "../exploreCopy";
import notHeld from "../../individual-fund/fixtures/summary_not_held.json";
import held from "../fixtures/summary_held.json";
import overview from "../fixtures/overview.json";
import readyOverview from "../fixtures/overview_report_ready.json";
import { OverviewTab } from "./OverviewTab";

it("follows S25: glance beside report card, fit under it, then what changed", () => {
  renderInShell(<OverviewTab summary={notHeld as SummaryResponse} overview={readyOverview as OverviewResult} fitSlot={<p>{copy.fitTitle}</p>} calcSlot={null} />);
  const two = screen.getByTestId("ex-ov-two");
  expect(two).toHaveClass("grid", "grid-cols-1", "lg:grid-cols-[1.5fr_1fr]");
  expect(within(within(two).getByTestId("ex-ov-col-main")).getByTestId("ex-fund-facts")).toBeInTheDocument();
  const side = within(two).getByTestId("ex-ov-col-side");
  const report = within(side).getByTestId("ex-ov-report");
  const context = within(side).getByTestId("ex-ov-context");
  const fit = within(side).getByTestId("ex-fund-fit-slot");
  expect(report.nextElementSibling).toBe(context);
  for (const [before, after] of [[context, fit], [two, screen.getByTestId("ex-ov-changed")], [screen.getByTestId("ex-ov-changed"), screen.getByTestId("ex-fund-calc-slot")]]) {
    expect(before.compareDocumentPosition(after) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  }
});

it("renders both named slots for a not-held fund without personal tiles", () => {
  renderInShell(<OverviewTab summary={notHeld as SummaryResponse} overview={overview as OverviewResult} fitSlot={<p>{copy.fitTitle}</p>} calcSlot={<p>{copy.calculator.title}</p>} />);
  expect(screen.getByTestId("ex-fund-facts")).toBeInTheDocument();
  expect(screen.getByTestId("ex-fund-fit-slot")).toHaveTextContent(copy.fitTitle);
  expect(screen.getByTestId("ex-fund-calc-slot")).toHaveTextContent(copy.calculator.title);
  expect(screen.queryByTestId("tile-value")).not.toBeInTheDocument();
});
it("reuses held tiles above the public facts band", () => {
  renderInShell(<OverviewTab summary={held as SummaryResponse} overview={overview as OverviewResult} fitSlot={null} calcSlot={null} />);
  const tile = screen.getByTestId("tile-value-figure");
  expect(tile).toHaveTextContent(formatRupees(held.tiles.current_value));
  expect(screen.getByTestId("tile-invested-figure")).toHaveTextContent(formatRupees(held.tiles.invested));
  expect(tile.compareDocumentPosition(screen.getByTestId("ex-fund-facts")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});
it("keeps score, rank, report card, what changed and unsupported facts out of the DOM", () => {
  const { container } = renderInShell(<OverviewTab summary={held as SummaryResponse} overview={overview as OverviewResult} fitSlot={null} calcSlot={null} />);
  for (const text of [copy.fund.score, copy.fund.rank, copy.fund.reportCard, copy.fund.whatChanged, copy.fund.simpleWords]) expect(screen.queryByText(text, { exact: false })).not.toBeInTheDocument();
  expect(container.querySelector('[data-testid*="score"], [data-testid*="rank"], [data-testid*="report-card"], [data-testid*="what-changed"]')).toBeNull();
  // Riskometer and Min SIP are glance tiles now (owner decision 14, 8 Dec), so they are no longer kept out.
});
