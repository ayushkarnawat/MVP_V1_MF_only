import { useRef, useState } from "react";
import { useParams } from "react-router";
import { FundPageFrame } from "@/features/individual-fund/FundPageFrame";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { AllocationCard } from "./components/AllocationCard";
<<<<<<< HEAD
import { ExpenseHistory } from "./components/ExpenseHistory";
=======
import { AumChart } from "./components/AumChart";
>>>>>>> ag/x4-aum
import { FundHeader } from "./components/FundHeader";
import { HoldingsTracker } from "./components/HoldingsTracker";
import { ManagerCard } from "./components/ManagerCard";
import { OverviewTab } from "./components/OverviewTab";
import { RiskTable } from "./components/RiskTable";
import { RollingStatsCard } from "./components/RollingStatsCard";
import { ScenarioTable } from "./components/ScenarioTable";
import { SchemeFacts } from "./components/SchemeFacts";
import { ScoreCard } from "./components/ScoreCard";
import { UpdatesList } from "./components/UpdatesList";
import { exploreCopy as copy } from "./exploreCopy";
import { fundTabs, type FundTab } from "./fundTabs";
import type { CalcSeriesResult, OverviewResult } from "./types";
import { useExploreSection } from "./useExploreSection";

const READY_TABS = fundTabs.filter((tab) => tab.ready);

export function ExploreFundPage() {
  const { schemeId = "" } = useParams<{ schemeId: string }>();
  const [activeTab, setActiveTab] = useState<FundTab["key"]>("overview");
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);

  const encodedId = encodeURIComponent(schemeId);
  const overview = useExploreSection<OverviewResult>(`/explore/funds/${encodedId}/overview`);
  const calcSeries = useExploreSection<CalcSeriesResult>(`/explore/funds/${encodedId}/calc-series`);

  const handleTabKeyDown = (event: React.KeyboardEvent<HTMLButtonElement>, index: number) => {
    let nextIndex: number | null = null;
    if (event.key === "ArrowRight") {
      nextIndex = (index + 1) % READY_TABS.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex = (index - 1 + READY_TABS.length) % READY_TABS.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = READY_TABS.length - 1;
    }
    if (nextIndex === null) return;
    event.preventDefault();
    const target = READY_TABS[nextIndex];
    setActiveTab(target.key);
    tabRefs.current[nextIndex]?.focus();
  };

  return (
    <div data-testid="ex-fund-page">
      <FundPageFrame
        mode="explore"
        chrome="none"
        schemeId={schemeId}
        tab="overview"
        aboveTabs={(ctx) => (
          <FundHeader summary={ctx.summary} held={ctx.summary.held} />
        )}
      >
        {(ctx) => (
          <div style={{ display: "grid", gap: "var(--space-4)" }}>
            <div
              data-testid="ex-fund-tabs"
              role="tablist"
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "var(--space-2)",
                padding: "var(--space-2)",
                background: "var(--ui-elevated)",
                border: "1px solid var(--ui-border)",
                borderRadius: "var(--radius-lg)",
              }}
            >
              {READY_TABS.map((tab, index) => {
                const selected = activeTab === tab.key;
                return (
                  <button
                    key={tab.key}
                    ref={(el) => {
                      tabRefs.current[index] = el;
                    }}
                    id={`ex-fund-tab-${tab.key}`}
                    role="tab"
                    type="button"
                    aria-selected={selected}
                    aria-controls={`ex-fund-panel-${tab.key}`}
                    tabIndex={selected ? 0 : -1}
                    onClick={() => setActiveTab(tab.key)}
                    onKeyDown={(event) => handleTabKeyDown(event, index)}
                    className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
                    style={{
                      padding: "var(--space-2) var(--space-3)",
                      borderRadius: "var(--radius-sm)",
                      background: selected ? "var(--ui-card)" : "transparent",
                      color: selected ? "var(--ui-text)" : "var(--ui-text-muted)",
                      fontFamily: "var(--font-body)",
                      fontSize: "var(--type-caption-size)",
                      fontWeight: selected
                        ? "var(--type-body-medium-weight)"
                        : "var(--type-body-weight)",
                      cursor: "pointer",
                    }}
                  >
                    {tab.label}
                  </button>
                );
              })}
            </div>

            {READY_TABS.map((tab) => (
              <div
                key={tab.key}
                id={`ex-fund-panel-${tab.key}`}
                role="tabpanel"
                aria-labelledby={`ex-fund-tab-${tab.key}`}
                hidden={activeTab !== tab.key}
              >
                {/* Release 1 builds content for Overview only; the other ready tabs render an empty panel. */}
                {tab.key === "portfolio" && <HoldingsTracker schemeId={schemeId} />}
                {tab.key === "portfolio" && <AllocationCard schemeId={schemeId} />}
                {tab.key === "overview" && (
                  <>
                    <SectionState
                      status={overview.status}
                      label={copy.fund.glance}
                      reason={overview.reason}
                      onRetry={overview.retry}
                    >
                      {overview.data && (
                        <OverviewTab
                          summary={ctx.summary}
                          overview={overview.data}
                          fitSlot={null}
                          calcSlot={
                            <SectionState
                              status={calcSeries.status}
                              label={copy.calculator.title}
                              reason={calcSeries.reason}
                              onRetry={calcSeries.retry}
                            >
                              {null}
                            </SectionState>
                          }
                        />
                      )}
                    </SectionState>
                    <ScoreCard schemeId={schemeId} />
                  </>
                )}
<<<<<<< HEAD
                {tab.key === "performance" && activeTab === "performance" && (
                  <ScenarioTable schemeId={schemeId} />
=======
                {tab.key === "performance" && (
                  <>
                    <ScenarioTable schemeId={schemeId} />
                    <RollingStatsCard schemeId={schemeId} />
                  </>
>>>>>>> ag/x4-perf
                )}
                {tab.key === "news" && activeTab === "news" && (
                  <UpdatesList schemeId={schemeId} />
                )}
                {tab.key === "risk" && activeTab === "risk" && (
                  <RiskTable schemeId={schemeId} planLabel={ctx.summary.scheme.plan} />
                )}
<<<<<<< HEAD
<<<<<<< HEAD
                {tab.key === "scheme-details" && activeTab === "scheme-details" && (
                  <SchemeFacts schemeId={schemeId} />
                )}
                {tab.key === "fund-manager" && activeTab === "fund-manager" && (
                  <ManagerCard schemeId={schemeId} amcName={ctx.summary.scheme.amc_name} />
=======
                {tab.key === "expenses" && (
                  <ExpenseHistory schemeId={schemeId} />
>>>>>>> ag/x4-expenses
=======
                {tab.key === "aum-flows" && (
                  <AumChart schemeId={schemeId} />
>>>>>>> ag/x4-aum
                )}
              </div>
            ))}
          </div>
        )}
      </FundPageFrame>
    </div>
  );
}
