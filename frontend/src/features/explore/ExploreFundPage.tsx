import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router";
import { FundPageFrame } from "@/features/individual-fund/FundPageFrame";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { paths } from "@/shell/nav/paths";
import { useImport, useScope } from "@/shell/scope/ScopeContext";
import { AllocationCard } from "./components/AllocationCard";
import { AumChart } from "./components/AumChart";
import { CalcTile } from "./components/CalcTile";
import { CalculatorCard } from "./components/CalculatorCard";
import { CompareToggle } from "./components/CompareToggle";
import { CompareTray } from "./components/CompareTray";
import { ExpenseHistory } from "./components/ExpenseHistory";
import { FundHeader } from "./components/FundHeader";
import { GrowthChart } from "./components/GrowthChart";
import { HoldingsTracker } from "./components/HoldingsTracker";
import { ManagerCard } from "./components/ManagerCard";
import { OverviewTab } from "./components/OverviewTab";
import { PortfolioFitCard } from "./components/PortfolioFitCard";
import { ReturnsTable } from "./components/ReturnsTable";
import { RiskTable } from "./components/RiskTable";
import { RollingStatsCard } from "./components/RollingStatsCard";
import { ScenarioTable } from "./components/ScenarioTable";
import { SchemeFacts } from "./components/SchemeFacts";
import { ScoreCard, extractNotScoredReason, getNotScoredChipText } from "./components/ScoreCard";
import { ShortHistoryNote, isShortHistory } from "./components/ShortHistoryNote";
import { UpdatesList } from "./components/UpdatesList";
import { VariantSwitch } from "./components/VariantSwitch";
import { WatchStar } from "./components/WatchStar";
import { exploreCopy as copy } from "./exploreCopy";
import { fundTabs, type FundTab } from "./fundTabs";
import type { ContractAScoreCard } from "@/types/qaFixes";
import { getFundScore } from "./api";
import type { CalcSeriesResult, FundScore, OverviewResult, ScoreUnavailable } from "./types";
import { useExploreSection } from "./useExploreSection";

const READY_TABS = fundTabs.filter((tab) => tab.ready);

export function ExploreFundPage() {
  const { schemeId = "" } = useParams<{ schemeId: string }>();
  const [searchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState<FundTab["key"]>(() => {
    const requested = searchParams.get("tab");
    return READY_TABS.some((tab) => tab.key === requested)
      ? (requested as FundTab["key"])
      : "overview";
  });
  // A link inside the page (for example a news item pointing at ?tab=portfolio) changes the query without remounting.
  const requestedTab = searchParams.get("tab");
  useEffect(() => {
    if (READY_TABS.some((tab) => tab.key === requestedTab)) setActiveTab(requestedTab as FundTab["key"]);
  }, [requestedTab]);
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const focusCalcRef = useRef(false);
  const navigate = useNavigate();
  const { viewMode, memberId } = useScope();
  const { openImport } = useImport();
  // Same scope rule as the Explore home: a selected member, otherwise the family.
  const scope = viewMode === "member" && memberId ? memberId : "family";
  const onAddStatement = () => (viewMode === "member" && memberId ? openImport(memberId) : openImport());

  const encodedId = encodeURIComponent(schemeId);
  const overview = useExploreSection<OverviewResult>(`/explore/funds/${encodedId}/overview`);
  const calcSeries = useExploreSection<CalcSeriesResult>(`/explore/funds/${encodedId}/calc-series`);
  const [scoreLoaded, setScoreLoaded] = useState<{
    id: string;
    data: FundScore | ContractAScoreCard | ScoreUnavailable | null;
  } | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    getFundScore(schemeId, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) setScoreLoaded({ id: schemeId, data: res });
      })
      .catch(() => {
        if (!controller.signal.aborted) setScoreLoaded({ id: schemeId, data: null });
      });
    return () => controller.abort();
  }, [schemeId]);

  const scoreData = scoreLoaded?.id === schemeId ? scoreLoaded.data : null;
  const notScoredChip = getNotScoredChipText(extractNotScoredReason(scoreData));
  // Owner decision 15 Dec 2026: with too little price history the page shows one line instead of return and
  // risk figures. Until the overview answers (or if it fails) the sections render as before.
  const history = overview.data?.history_status;
  const shortHistory = isShortHistory(history);

  // "Open calculator" switches tabs; the Overview panel then hides, so move focus to the calculator heading.
  useEffect(() => {
    if (!focusCalcRef.current || activeTab !== "performance") return;
    const heading = document.getElementById("ex-calc-heading");
    if (!heading) return;
    focusCalcRef.current = false;
    heading.scrollIntoView?.({ block: "start" });
    heading.focus();
  }, [activeTab, calcSeries.data]);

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
    <div data-testid="ex-fund-page" style={{ display: "grid", gap: "var(--space-4)" }}>
      {/* X3-12: the compare tray strip sits at the top of the fund page; it renders nothing when empty. */}
      <CompareTray />
      <FundPageFrame
        mode="explore"
        chrome="none"
        schemeId={schemeId}
        tab="overview"
        aboveTabs={(ctx) => (
          <>
            <FundHeader
              summary={ctx.summary}
              held={ctx.summary.held}
              notScoredChip={notScoredChip}
              star={<WatchStar schemeId={ctx.summary.scheme.id} fundName={ctx.summary.scheme.name} />}
              compare={<CompareToggle schemeId={ctx.summary.scheme.id} fundName={ctx.summary.scheme.name} />}
            />
            {/* X1-20: one card under the header; choosing a plan or option opens that sibling's page. */}
            <VariantSwitch
              variants={ctx.summary.variants ?? []}
              current={ctx.summary.scheme.id}
              onSelect={(id) => navigate(paths.explore.fund(id))}
            />
          </>
        )}
      >
        {(ctx) => (
          <div style={{ display: "grid", gap: "var(--space-4)" }}>
            <div
              data-testid="ex-fund-tabs"
              role="tablist"
              aria-label={copy.fund.tabsLabel}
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
                style={{ display: activeTab === tab.key ? "grid" : "none", gap: "var(--space-4)" }}
              >
                {/* Release 1 builds content for Overview only; the other ready tabs render an empty panel. */}
                {tab.key === "portfolio" && <HoldingsTracker schemeId={schemeId} />}
                {tab.key === "portfolio" && <AllocationCard schemeId={schemeId} />}
                {tab.key === "overview" && (
                  <>
                    <ShortHistoryNote status={history} testId="ex-short-history-overview" />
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
                          fitSlot={
                            <PortfolioFitCard schemeId={schemeId} scope={scope} onAddStatement={onAddStatement} />
                          }
                          calcSlot={shortHistory ? null : (
                            <SectionState
                              status={calcSeries.status}
                              label={copy.calculator.title}
                              reason={calcSeries.reason}
                              onRetry={calcSeries.retry}
                            >
                              {/* X1-18: the Overview shows the tile; the full calculator sits on the Performance tab. */}
                              {calcSeries.data && (
                                <CalcTile series={calcSeries.data} onOpen={() => { focusCalcRef.current = true; setActiveTab("performance"); }} />
                              )}
                            </SectionState>
                          )}
                        />
                      )}
                    </SectionState>
                    <ScoreCard schemeId={schemeId} prefetched={scoreData} />
                  </>
                )}
                {tab.key === "performance" && shortHistory && (
                  <ShortHistoryNote status={history} testId="ex-short-history-performance" />
                )}
                {tab.key === "performance" && !shortHistory && (
                  <>
                    <GrowthChart schemeId={schemeId} />
                    <ReturnsTable schemeId={schemeId} />
                    <ScenarioTable schemeId={schemeId} />
                    <RollingStatsCard schemeId={schemeId} />
                    {calcSeries.data && <CalculatorCard series={calcSeries.data} />}
                  </>
                )}
                {tab.key === "news" && activeTab === "news" && (
                  <UpdatesList schemeId={schemeId} />
                )}
                {tab.key === "risk" && shortHistory && (
                  <ShortHistoryNote status={history} testId="ex-short-history-risk" />
                )}
                {tab.key === "risk" && activeTab === "risk" && !shortHistory && (
                  <RiskTable schemeId={schemeId} planLabel={ctx.summary.scheme.plan} />
                )}
                {tab.key === "scheme-details" && activeTab === "scheme-details" && (
                  <SchemeFacts schemeId={schemeId} />
                )}
                {tab.key === "fund-manager" && activeTab === "fund-manager" && (
                  <ManagerCard schemeId={schemeId} amcName={ctx.summary.scheme.amc_name} />
                )}
                {tab.key === "expenses" && activeTab === "expenses" && (
                  <ExpenseHistory schemeId={schemeId} />
                )}
                {tab.key === "aum-flows" && activeTab === "aum-flows" && (
                  <AumChart schemeId={schemeId} />
                )}
              </div>
            ))}
          </div>
        )}
      </FundPageFrame>
    </div>
  );
}
