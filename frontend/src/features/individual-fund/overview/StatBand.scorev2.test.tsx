import { cleanup, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { fixture } from "../fixtures";
import type { SummaryResponse } from "../types";
import { StatBand } from "./StatBand";

vi.mock("./FundScoreSection", () => ({
  FundScoreSection: ({ schemeId }: { schemeId: string }) => <div data-testid="fund-score-section" data-scheme-id={schemeId} />,
}));
afterEach(cleanup);
const summary = fixture<SummaryResponse>("summary_family");
it("portfolio_mounts_v2_with_summary_scheme_id_and_no_v1_ring", () => {
  renderInShell(<StatBand summary={summary} mode="portfolio" />);
  expect(screen.getByTestId("fund-score-section")).toHaveAttribute("data-scheme-id", summary.scheme.id);
  expect(screen.queryByTestId("score-card")).not.toBeInTheDocument();
  expect(screen.queryByTestId("score-ring-arc")).not.toBeInTheDocument();
  expect(screen.getByTestId("tile-value")).toBeInTheDocument();
});
it("explore_mode_does_not_mount_the_portfolio_wrapper", () => {
  renderInShell(<StatBand summary={summary} mode="explore" />);
  expect(screen.queryByTestId("fund-score-section")).not.toBeInTheDocument();
  expect(screen.queryByTestId("score-card")).not.toBeInTheDocument();
});
