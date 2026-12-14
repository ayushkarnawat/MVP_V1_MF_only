import { cleanup, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { fixture } from "../fixtures";
import type { ScoreResponse, SummaryResponse } from "../types";
import type { FundSection } from "../useFundSection";
import { StatBand } from "./StatBand";

vi.mock("./FundScoreSection", () => ({
  FundScoreSection: ({ schemeId }: { schemeId: string }) => <div data-testid="fund-score-section" data-scheme-id={schemeId} />,
}));
afterEach(cleanup);
const summary = fixture<SummaryResponse>("summary_family");
const score: FundSection<ScoreResponse> = {
  status: "ready", data: fixture<ScoreResponse>("score_stored"), reason: null, error: null, retry: vi.fn(),
};
it("portfolio_mounts_v2_with_summary_scheme_id_and_no_v1_ring", () => {
  renderInShell(<StatBand summary={summary} score={score} mode="portfolio" />);
  expect(screen.getByTestId("fund-score-section")).toHaveAttribute("data-scheme-id", summary.scheme.id);
  expect(screen.queryByTestId("score-card")).not.toBeInTheDocument();
  expect(screen.queryByTestId("score-ring-arc")).not.toBeInTheDocument();
  expect(screen.getByTestId("tile-value")).toBeInTheDocument();
});
it("explore_mode_does_not_mount_the_portfolio_wrapper", () => {
  renderInShell(<StatBand summary={summary} score={score} mode="explore" />);
  expect(screen.queryByTestId("fund-score-section")).not.toBeInTheDocument();
  expect(screen.queryByTestId("score-card")).not.toBeInTheDocument();
});
