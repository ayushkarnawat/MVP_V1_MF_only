import { Suspense, useState } from "react";
import type { ContractBWealth } from "@/types/qaFixes";
import { PageSearch } from "@/components/search/PageSearch";
import { useWealthSeries } from "@/components/wealth-graph/useWealthSeries";
import { rowsInScope } from "@/lib/freshness/format";
import { useFreshness } from "@/lib/freshness/useFreshness";
import { paths } from "@/shell/nav/paths";
import { useAppNavigate } from "@/shell/nav/useAppNavigate";
import { BriefingCard, LivesView, MiraErrorBoundary, useMira } from "@/shell";
import { useImport, useScope } from "../../shell/scope/ScopeContext";
import {
  getAllocation,
  getBenchmarks,
  getHomeSummary,
  getMovers,
  getMoversAll,
  getWealthSeries,
  getWorthALook,
} from "./api";
import {
  pickBenchmarks,
  readStoredBenchmarks,
  writeStoredBenchmarks,
} from "@/components/wealth-graph/benchmarkChoice";
import type { DateRange } from "./components/DateRangeCalendar";
import { istToday } from "../../lib/homeToday";
import { Allocation } from "./sections/Allocation";
import { ShareOfWealth } from "./ShareOfWealth";
import { Glance } from "./sections/Glance";
import { Greeting } from "./sections/Greeting";
import { Movers } from "./sections/Movers";
import { News } from "./sections/News";
import { WealthCard } from "./sections/WealthCard";
import { WorthALook } from "./sections/WorthALook";
import type {
  HomePeriod,
  HomeScopeArg,
  MoversView,
} from "./types";
import { useHomeSection } from "./useHomeSection";
import { useNews } from "./useNews";
import { useStaleWhileLoading } from "./useStaleWhileLoading";

export function HomePage({ today, contractWealth: contractWealthProp = null }: { today?: string; contractWealth?: ContractBWealth | null } = {}) {
  const todayIso = today ?? istToday();
  const { viewMode, memberId, scopeKey, selectedMember, userId, setMember, setAggregate } = useScope();
  const { openImport } = useImport();
  const { openMira, activeSheet, closeSheet, status: miraStatus } = useMira();
  const navigate = useAppNavigate();
  const freshness = useFreshness();
  const scopedFreshness = freshness.data ? rowsInScope(freshness.data.rows, { viewMode, memberId }) : undefined;
  const scope: HomeScopeArg = { viewMode, memberId };

  const [period, setPeriod] = useState<HomePeriod>("1M");
  const [appliedRange, setAppliedRange] = useState<{ from: string; to: string } | null>(null);
  const [draftRange, setDraftRange] = useState<DateRange>({ from: null, to: null });
  const [chosenBenchmarks, setChosenBenchmarks] = useState<string[]>(() => readStoredBenchmarks());
  const [hidden, setHidden] = useState<boolean>(false);
  const [moversView, setMoversView] = useState<MoversView>("sector");
  const [topMoverRequest, setTopMoverRequest] = useState<{ name: string; schemeId: string | null; token: number } | null>(null);

  const summary = useHomeSection(signal => getHomeSummary(scope, signal), [scopeKey]);
  const benchmarks = useHomeSection(signal => getBenchmarks(scope, signal), [scopeKey]);
  const allocation = useHomeSection(signal => getAllocation(scope, signal), [scopeKey]);
  const worth = useHomeSection(signal => getWorthALook(scope, signal), [scopeKey]);
  // The household wealth object rides on the summary payload; a prop (tests) still wins.
  const contractWealth = contractWealthProp ?? summary.data?.wealth ?? null;

  const benchmarkOptions = benchmarks.data?.options ?? [];
  const benchmarkSettled = benchmarks.status !== "loading";
  const selectedBenchmarks = benchmarks.data
    ? pickBenchmarks(benchmarks.data.options, chosenBenchmarks, benchmarks.data.recommended_index)
    : [];

  const wealth = useWealthSeries(
    scope,
    period,
    appliedRange,
    selectedBenchmarks,
    { loadSeries: getWealthSeries, enabled: benchmarkSettled },
  );

  const moversRaw = useHomeSection(signal => getMovers(scope, moversView, signal), [scopeKey, moversView]);
  const movers = useStaleWhileLoading(moversRaw, scopeKey);

  // Last, so the request goes out after the other sections' requests.
  const news = useNews(scope, scopeKey);

  const handlePeriodChange = (next: HomePeriod) => {
    if (next === "custom" && !appliedRange) {
      return;
    }
    setPeriod(next);
  };

  const handleRangeChange = (range: DateRange) => {
    setDraftRange(range);
    if (range.from && range.to) {
      setAppliedRange({ from: range.from, to: range.to });
      setPeriod("custom");
    }
  };

  // The greeting's top mover: show the Fund grouping and open that fund's popup in the movers card.
  const handleTopMover = () => {
    const name = summary.data?.top_contributor;
    if (!name) return;
    setMoversView("fund");
    const schemeId = summary.data?.top_contributor_scheme_id ?? null;
    setTopMoverRequest(previous => ({ name, schemeId, token: (previous?.token ?? 0) + 1 }));
  };

  const handleBenchmarksChange = (indices: string[]) => {
    setChosenBenchmarks(indices);
    writeStoredBenchmarks(indices);
  };

  const importForScope = () => {
    if (viewMode === "member" && memberId) {
      openImport(memberId);
    } else {
      openImport();
    }
  };

  const noHoldings = summary.status === "data" && summary.data !== null && !summary.data.has_holdings;

  const glanceStatus: "loading" | "error" | "data" =
    summary.status === "error"
      ? "error"
      : summary.status === "loading" || movers.status === "loading"
        ? "loading"
        : "data";

  return (
    <div data-testid="home-page" className="space-y-6">
      <div data-testid="home-greeting">
        <Greeting
          status={summary.status}
          summary={summary.data}
          onImport={openImport}
          onTopMover={handleTopMover}
          freshnessRows={scopedFreshness}
          mfcLive={freshness.data?.mfc_live ?? false}
          onManageFreshness={() => navigate(paths.profileNotifications())}
          search={
            <PageSearch
              pageKey="home"
              noun="funds"
              total={0}
              matched={0}
              chipsAllowed={[]}
              jumpOnly
              userId={userId ?? null}
            />
          }
        />
      </div>

      <div data-testid="home-wealth" data-mira-card="home-wealth">
        {activeSheet === "lives" ? (
          <MiraErrorBoundary fallback={() => null} onError={() => closeSheet?.()}>
            <Suspense fallback={null}>
              <LivesView
                key={scopeKey}
                memberName={selectedMember?.name ?? miraStatus?.name ?? ""}
                memberId={viewMode === "member" ? memberId : null}
                language={miraStatus?.language}
                hidden={hidden}
                onClose={() => closeSheet?.()}
              />
            </Suspense>
          </MiraErrorBoundary>
        ) : (
          <WealthCard
            status={wealth.status}
            data={wealth.data}
            scope={viewMode}
            memberName={selectedMember?.name ?? null}
            period={period}
            onPeriodChange={handlePeriodChange}
            customRange={draftRange}
            onCustomRangeChange={handleRangeChange}
            today={todayIso}
            benchmarkOptions={benchmarkOptions}
            benchmarks={selectedBenchmarks}
            onBenchmarksChange={handleBenchmarksChange}
            hidden={hidden}
            onToggleHidden={() => setHidden(value => !value)}
            onRetry={wealth.retry}
            refreshing={wealth.refreshing}
            onImport={importForScope}
            onInfo={() => openMira({ ask: "How is this calculated?", page: { route: "/home", card: "home-wealth" } })}
            contractWealth={contractWealth}
          />
        )}
      </div>

      <MiraErrorBoundary fallback={() => null}><BriefingCard hidden={hidden} /></MiraErrorBoundary>

      {(allocation.status === "data" || contractWealth) && (
        <ShareOfWealth data={allocation.data} contractWealth={contractWealth} />
      )}

      {!noHoldings && (
        <>
          <div data-testid="home-grid" className="grid gap-6 xl:grid-cols-2">
            <div data-testid="home-glance" className="empty:hidden xl:col-start-1">
              <Glance
                status={glanceStatus}
                summary={summary.data}
                movers={movers.data}
                onOpen={() => openMira({ ask: "Understand today's change", page: { route: "/home", card: "home-wealth" } })}
              />
            </div>
            <div data-testid="home-allocation" data-mira-card="home-allocation" className="xl:col-start-2 xl:row-span-2 xl:row-start-1">
              <Allocation
                status={allocation.status}
                data={allocation.data}
                scope={viewMode}
                memberName={selectedMember?.name ?? null}
                onSelectMember={setMember}
                onShowFamily={setAggregate}
                onRetry={allocation.retry}
                contractWealth={contractWealth}
              />
            </div>
            <div data-testid="home-movers" className="xl:col-start-1">
              <Movers
                status={movers.status}
                data={movers.data}
                view={moversView}
                onViewChange={setMoversView}
                onRetry={movers.retry}
                refreshing={movers.refreshing}
                openRequest={topMoverRequest}
                loadAll={nextView => getMoversAll(scope, nextView)}
                hideValues={hidden}
              />
            </div>
          </div>

          <div data-testid="home-worth" className="empty:hidden">
            <WorthALook
              status={worth.status}
              data={worth.data}
            />
          </div>

          <div data-testid="home-news" className="empty:hidden">
            <News
              status={news.status}
              data={news.data}
              refreshing={news.refreshing}
              onRefresh={news.refresh}
            />
          </div>
        </>
      )}
    </div>
  );
}

export default HomePage;
