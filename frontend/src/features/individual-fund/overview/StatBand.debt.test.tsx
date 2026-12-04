import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { fixture } from "../fixtures";
import { debtFunds } from "../fixtures/debtFund";
import type { CompositionResponse, ScoreResponse, SummaryResponse } from "../types";
import type { FundSection } from "../useFundSection";
import { StatBand } from "./StatBand";

const score: FundSection<ScoreResponse> = {
  status: "ready", data: fixture<ScoreResponse>("score_stored"), reason: null, error: null, retry: vi.fn(),
};
const mount = (summary: SummaryResponse, composition: CompositionResponse) =>
  renderInShell(<StatBand summary={summary} score={score} composition={composition} />);

describe("StatBand debt cells", () => {
  it("adds YTM and modified duration in the info colour for a debt profile", () => {
    mount(debtFunds.corporate.summary, debtFunds.corporate.composition);
    expect(screen.getByText("YTM")).toBeInTheDocument();
    expect(screen.getByText("7.38%")).toHaveClass("text-[var(--info-text)]");
    expect(screen.getByText("Mod. duration")).toBeInTheDocument();
    expect(screen.getByText("3.10 yrs")).toHaveClass("text-[var(--info-text)]");
  });

  it.each(["ytm", "modified_duration"] as const)("omits the %s cell when its value is null", metric => {
    const composition = structuredClone(debtFunds.corporate.composition);
    composition.debt_profile![metric] = null;
    mount(debtFunds.corporate.summary, composition);
    expect(screen.queryByText(metric === "ytm" ? "YTM" : "Mod. duration")).not.toBeInTheDocument();
    expect(screen.getByText(metric === "ytm" ? "Mod. duration" : "YTM")).toBeInTheDocument();
  });

  it("shows neither debt cell for an equity fund", () => {
    mount(fixture<SummaryResponse>("summary_family"), fixture<CompositionResponse>("composition"));
    expect(screen.queryByText("YTM")).not.toBeInTheDocument();
    expect(screen.queryByText("Mod. duration")).not.toBeInTheDocument();
  });
});
