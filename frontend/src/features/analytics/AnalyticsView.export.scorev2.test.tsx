import { beforeEach, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { AnalyticsView } from "./AnalyticsView";
import { ANALYTICS_SECTION_NAMES } from "./types";
import { postExportPdf } from "./api";
import { fetchFundScores } from "@/features/fund-scores/api";
import type { FundScoresPayload, FundScoresUnavailable } from "@/features/fund-scores/types";
import scoresGolden from "@/features/fund-scores/fixtures/fund_scores.json";
import hiddenGolden from "@/features/fund-scores/fixtures/fund_scores_hidden.json";

vi.mock("./api");
vi.mock("@/features/fund-scores/api");
vi.mock("./useAnalyticsScope", () => ({
  isSectionSettled: () => true,
  useAnalyticsScope: () => ({ sections: Object.fromEntries(ANALYTICS_SECTION_NAMES.map(name =>
    [name, { payload: null, computed_at: "2026-12-09T10:00:00Z", failed_at: null }])), recomputing: false }),
}));

const ready = scoresGolden as FundScoresPayload;
const keys = ["scopeName", "allocation", "ter", "terComparison", "ranking", "fundRanking", "fundManager",
  "scoreSummary", "portfolioBenchmark", "fundBenchmark", "assetAllocation", "capAllocation", "stockHoldings",
  "overlap", "valuation", "investmentWithdrawal"];

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(fetchFundScores).mockResolvedValue(ready);
  vi.mocked(postExportPdf).mockResolvedValue(new Blob());
  URL.createObjectURL = vi.fn(() => "blob:example");
  URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
});

async function download(aggregate = true) {
  render(<AnalyticsView viewMode={aggregate ? "aggregate" : "member"} memberId={aggregate ? null : "example-member"} />);
  fireEvent.click(screen.getByRole("button", { name: "Download PDF" }));
  await waitFor(() => expect(postExportPdf).toHaveBeenCalledOnce());
  await waitFor(() => expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:example"));
  return vi.mocked(postExportPdf).mock.calls[0][0].payload;
}

it.each([true, false])("payload_has_fund_scores_last (aggregate=%s)", async aggregate => {
  const payload = await download(aggregate);
  expect(fetchFundScores).toHaveBeenCalledWith(aggregate ? "combined" : "example-member");
  expect(Object.keys(payload)).toEqual([...keys, "fund_scores"]);
  expect(payload.fund_scores).toEqual(ready);
});

it("payload_fund_scores_null_when_hidden", async () => {
  vi.mocked(fetchFundScores).mockResolvedValue(hiddenGolden as FundScoresUnavailable);
  expect((await download()).fund_scores).toBeNull();
});

it("export_still_succeeds_when_fund_scores_fetch_fails", async () => {
  vi.mocked(fetchFundScores).mockRejectedValue(new Error("Example failure"));
  expect((await download()).fund_scores).toBeNull();
  expect(screen.queryByText("Example failure")).not.toBeInTheDocument();
});

it("existing_payload_keys_unchanged", async () => {
  const { fund_scores: _scores, ...payload } = await download();
  expect(Object.keys(payload)).toEqual(keys);
  expect(payload).toEqual(Object.fromEntries(keys.map(key => [key, key === "scopeName" ? "Family Aggregate" : null])));
});
