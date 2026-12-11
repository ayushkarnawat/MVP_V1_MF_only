import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { getFundScore } from "@/features/explore/api";
import type { FundScore, ScoreUnavailable } from "@/features/explore/types";
import { FundScoreSection } from "./FundScoreSection";
import ready from "./fixtures/score_ready_with_diagnostics.json";
import unavailable from "./fixtures/score_unavailable.json";

vi.mock("@/features/explore/api", () => ({ getFundScore: vi.fn() }));
vi.mock("@/features/explore/components/ScoreCard", () => ({
  ScoreCard: ({ schemeId }: { schemeId: string }) => <div data-testid="shared-score-card" data-scheme-id={schemeId} />,
}));
afterEach(cleanup);
// Braces: a returned mock would be run by vitest as the hook teardown and hang on the never-resolving implementation.
beforeEach(() => { vi.mocked(getFundScore).mockReset(); });
it.each(["ready", "provisional", "small_peer_group", "data_incomplete", "held", "not_scored"] as const)(
  "%s_reuses_explore_card_then_diagnostics_from_the_same_endpoint",
  async (state) => {
    vi.mocked(getFundScore).mockResolvedValue({ ...ready, state } as FundScore);
    renderInShell(<FundScoreSection schemeId={ready.scheme_id} />);
    const root = await screen.findByTestId("fund-score-section");
    const card = screen.getByTestId("shared-score-card");
    expect(card).toHaveAttribute("data-scheme-id", ready.scheme_id);
    expect(root).toContainElement(card);
    expect(card.compareDocumentPosition(screen.getByTestId("risk-diagnostics")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    fireEvent.click(screen.getByTestId("risk-diagnostics-toggle"));
    expect(within(screen.getByTestId("risk-diagnostics-row-alpha")).getByText("2.1%")).toBeVisible();
    expect(getFundScore).toHaveBeenCalledWith(ready.scheme_id, expect.any(AbortSignal));
    expect(screen.queryByTestId("score-ring-arc")).not.toBeInTheDocument();
  },
);
it("test_unavailable_renders_nothing", async () => {
  vi.mocked(getFundScore).mockResolvedValue(unavailable as ScoreUnavailable);
  const view = renderInShell(<FundScoreSection schemeId={ready.scheme_id} />);
  await waitFor(() => expect(getFundScore).toHaveBeenCalled());
  expect(view.container).toBeEmptyDOMElement();
});
it("does_not_show_old_diagnostics_when_scheme_changes_and_aborts_on_unmount", async () => {
  vi.mocked(getFundScore).mockResolvedValueOnce(ready as FundScore);
  const view = renderInShell(<FundScoreSection schemeId={ready.scheme_id} />);
  await screen.findByTestId("fund-score-section");
  vi.mocked(getFundScore).mockImplementation(() => new Promise(() => {}));
  view.rerender(<FundScoreSection schemeId="00000000-0000-0000-0000-000000000003" />);
  expect(screen.queryByTestId("risk-diagnostics")).not.toBeInTheDocument();
  await waitFor(() => expect(getFundScore).toHaveBeenCalledTimes(2));
  const signal = vi.mocked(getFundScore).mock.calls[1][1];
  view.unmount();
  expect(signal?.aborted).toBe(true);
});
