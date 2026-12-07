import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router";
import { NoteThisButton } from "@/components/journal/NoteThisButton";
import { fundPageApi } from "./api";
import { FundPageFrame } from "./FundPageFrame";
import { useFundPageScope, useFundSection } from "./useFundSection";
import { CreditQualityBar } from "./overview/CreditQualityBar";
import { DebtProfileBand } from "./overview/DebtProfileBand";
import { DebtStateNotes } from "./overview/DebtStateNotes";
import { FundAllocation } from "./overview/FundAllocation";
import { InvestmentDetails } from "./overview/InvestmentDetails";
import { MaturityLadder } from "./overview/MaturityLadder";
import { NotScoredCard } from "./overview/NotScoredCard";
import { CurrentReturnsChart } from "./overview/CurrentReturnsChart";
import { PerformanceChart } from "./overview/PerformanceChart";
import { ReturnsModeToggle } from "./overview/ReturnsModeToggle";
import { ReturnsTable } from "./overview/ReturnsTable";
import { RiskMetrics } from "./overview/RiskMetrics";
import { StatBand } from "./overview/StatBand";
import { TopHoldings } from "./overview/TopHoldings";
import type { CompositionResponse, FundPageMode, ReturnsMode, ReturnsResponse, ScoreResponse } from "./types";

export function OverviewPage({ schemeId, mode: pageMode = "portfolio", basePath }: { schemeId: string; mode?: FundPageMode; basePath?: string }) {
  const scope = useFundPageScope();

  const score = useFundSection<ScoreResponse>(
    (signal) => fundPageApi.score(schemeId, scope, signal),
    [schemeId, scope],
    { enabled: pageMode === "portfolio" }
  );

  // The returns basis is shared by the performance card (graph) and the Returns table. The Current request is
  // made once, when Actual XIRR is first chosen, and read by both.
  const [selectedMode, setMode] = useState<ReturnsMode>("inception");
  const mode = pageMode === "explore" ? "inception" : selectedMode;
  const [wantCurrent, setWantCurrent] = useState(false);
  // Keyboard users: the toggle is drawn in a different card per mode, so the button that has focus is replaced.
  // When focus was inside the performance card, it is handed to the same option in the card that is now shown.
  const perfSlot = useRef<HTMLDivElement>(null);
  const refocusToggle = useRef(false);
  useEffect(() => {
    if (!refocusToggle.current) return;
    refocusToggle.current = false;
    const buttons = perfSlot.current?.querySelectorAll<HTMLElement>('[role="group"][aria-label="Returns basis"] button[aria-pressed="true"]');
    [...(buttons ?? [])].find(button => !button.closest("[hidden]"))?.focus();
  }, [mode]);
  const changeMode = (next: ReturnsMode) => {
    refocusToggle.current = perfSlot.current?.contains(document.activeElement) ?? false;
    setMode(next);
    if (next === "current") setWantCurrent(true);
  };
  const current = useFundSection<ReturnsResponse>(
    (signal) => fundPageApi.returns(schemeId, "current", scope, signal),
    [schemeId, scope],
    { enabled: pageMode === "portfolio" && wantCurrent }
  );
  const toggle = <ReturnsModeToggle pageMode={pageMode} mode={mode} onChange={changeMode} />;

  // Fund-level composition: single request shared by Top 10 Holdings and Fund Allocation
  const composition = useFundSection<CompositionResponse>(
    (signal) => fundPageApi.composition(schemeId, signal),
    [schemeId]
  );
  const isDebt = composition.status === "ready" && composition.data?.kind === "debt";

  return (
    <FundPageFrame
      schemeId={schemeId}
      mode={pageMode}
      basePath={basePath}
      tab="overview"
      aboveTabs={(ctx) => (
        <StatBand
          mode={pageMode}
          summary={ctx.summary}
          score={score}
          refreshing={ctx.refreshing}
          composition={composition.status === "ready" ? composition.data : null}
        />
      )}
    >
      {(ctx) => (
        <div className="space-y-4">
          <div className="flex justify-end">
            <NoteThisButton
              prefill={{
                source: "fund_page",
                links: [{ kind: "scheme", targetId: schemeId, label: ctx.summary.scheme.name }],
              }}
            />
          </div>
          {isDebt && composition.data ? (
            <DebtStateNotes composition={composition.data} />
          ) : null}
          {/* Narrow screen order: Performance, Details, Returns, Risk, Top 10, Allocation */}
          <div
            data-testid="overview-grid"
            className="grid gap-5 xl:grid-cols-[minmax(0,62fr)_minmax(0,38fr)]"
          >
          <div
            data-testid="overview-left"
            className="contents min-w-0 xl:block xl:space-y-5"
          >
            <div
              ref={perfSlot}
              data-testid="slot-performance"
              className="order-1 min-w-0 xl:order-none"
            >
              {/* Kept mounted (hidden) in Actual XIRR so the chosen period, the hidden lines and the loaded data survive the switch. */}
              <div hidden={mode !== "inception"}>
                <PerformanceChart
                  schemeId={schemeId}
                  fundName={ctx.summary.scheme.name}
                  toggleSlot={toggle}
                />
              </div>
              {mode === "current" && (
                <CurrentReturnsChart
                  current={current}
                  fundName={ctx.summary.scheme.name}
                  toggleSlot={toggle}
                  onShowModel={() => changeMode("inception")}
                />
              )}
            </div>
            <div
              data-testid="slot-returns"
              className="order-3 min-w-0 xl:order-none"
            >
              <ReturnsTable
                schemeId={schemeId}
                scope={ctx.scope}
                fundName={ctx.summary.scheme.name}
                mode={mode}
                current={current}
              />
            </div>
            <div
              data-testid="slot-top-holdings"
              className="order-5 min-w-0 xl:order-none"
            >
              <TopHoldings schemeId={schemeId} composition={composition} />
            </div>
          </div>

          <div
            data-testid="overview-right"
            className="contents min-w-0 xl:block xl:space-y-5"
          >
            {isDebt && composition.data ? (
              <>
                <DebtProfileBand composition={composition.data} />
                <CreditQualityBar composition={composition.data} />
                <MaturityLadder composition={composition.data} />
                {pageMode === "portfolio" && <NotScoredCard />}
              </>
            ) : null}
            {pageMode === "portfolio" && (
            <div
              data-testid="slot-details"
              className="order-2 min-w-0 xl:order-none"
            >
              <InvestmentDetails
                composition={composition.status === "ready" ? composition.data : null}
                mode={pageMode}
                summary={ctx.summary}
                refreshing={ctx.refreshing}
              />
            </div>
            )}
            <div
              data-testid="slot-risk"
              className="order-4 min-w-0 xl:order-none"
            >
              <RiskMetrics schemeId={schemeId} />
            </div>
            <div
              data-testid="slot-allocation"
              className="order-6 min-w-0 xl:order-none"
            >
              <FundAllocation
                composition={composition}
                currentValue={
                  ctx.summary.held ? ctx.summary.tiles.current_value : null
                }
              />
            </div>
          </div>
          </div>
        </div>
      )}
    </FundPageFrame>
  );
}

export default function OverviewRoute() {
  const { schemeId } = useParams();
  return <OverviewPage schemeId={schemeId ?? ""} />;
}
