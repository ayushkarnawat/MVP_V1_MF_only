import { screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import type { OverviewResult, SummaryResponse } from "../types";
import { formatRupees } from "../exploreFormat";
import { exploreCopy as copy } from "../exploreCopy";
import notHeld from "../../individual-fund/fixtures/summary_not_held.json";
import held from "../fixtures/summary_held.json";
import overview from "../fixtures/overview.json";
import { OverviewTab } from "./OverviewTab";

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
  for (const text of [copy.fund.score, copy.fund.rank, copy.fund.reportCard, copy.fund.whatChanged, copy.fund.simpleWords, copy.fund.riskometer, copy.fund.minimumSip]) expect(screen.queryByText(text, { exact: false })).not.toBeInTheDocument();
  expect(container.querySelector('[data-testid*="score"], [data-testid*="rank"], [data-testid*="report-card"], [data-testid*="what-changed"], [data-testid*="riskometer"]')).toBeNull();
});
