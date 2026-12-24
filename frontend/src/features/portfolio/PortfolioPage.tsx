import { useRef } from "react";
import { ChevronDown, Plus, TriangleAlert } from "lucide-react";
import { InvestmentsAssetRows } from "@/shell/InvestmentsAssetRows";
import { getInvestmentsAllocation, useAssetClassesEnabled } from "@/shell/investmentsAllocation";
import { PageSearch } from "@/components/search/PageSearch";
import { PageLayout } from "@/shell/layout/PageLayout";
import { useImport, useScope } from "@/shell/scope/ScopeContext";
import {
  getPortfolioAllocation,
  getPortfolioInsights,
  getPortfolioSummary,
  getPortfolioValueSeries,
} from "./api";
import { isEmptyPortfolio } from "./portfolioCopy";
import { memberTitleName } from "./portfolioFormat";
import { FamilyMembers } from "./sections/FamilyMembers";
import { InstrumentAllocation } from "./sections/InstrumentAllocation";
import { QuickInsights } from "./sections/QuickInsights";
import { SummaryStrip } from "./sections/SummaryStrip";
import type { MemberValue, PortfolioScopeArg, PortfolioSummaryResponse } from "./types";
import { usePortfolioSection } from "./usePortfolioSection";

const SERIES_DAYS = 30;

export default function PortfolioPage() {
  const {
    viewMode,
    memberId,
    members,
    selectedMember,
    scopeKey,
    userId,
    setMember,
    setAggregate,
  } = useScope();
  const { openImport } = useImport();

  const scope: PortfolioScopeArg = { viewMode, memberId };

  const summary = usePortfolioSection(
    (signal) => getPortfolioSummary(scope, signal),
    [scopeKey]
  );

  const allocation = usePortfolioSection(
    (signal) => getPortfolioAllocation(scope, signal),
    [scopeKey]
  );

  // MF-only users (Gold and Real Estate both off) make no class-allocation call at all.
  const assetClasses = useAssetClassesEnabled();
  const classes = usePortfolioSection(
    signal => assetClasses ? getInvestmentsAllocation(scope, signal) : Promise.resolve(null),
    [scopeKey, assetClasses]
  );

  const series = usePortfolioSection(
    (signal) => getPortfolioValueSeries(scope, SERIES_DAYS, signal),
    [scopeKey]
  );

  const insights = usePortfolioSection(
    (signal) => getPortfolioInsights(scope, signal),
    [scopeKey]
  );

  const memberKey = members.map((member) => member.id).join(",");
  const lastAggregateSummaryRef = useRef<{
    memberKey: string;
    data: PortfolioSummaryResponse;
  } | null>(null);
  if (lastAggregateSummaryRef.current?.memberKey !== memberKey) {
    lastAggregateSummaryRef.current = null;
  }
  if (
    viewMode === "aggregate" &&
    summary.status === "data" &&
    summary.data !== null
  ) {
    lastAggregateSummaryRef.current = { memberKey, data: summary.data };
  }

  const familySummary = usePortfolioSection<PortfolioSummaryResponse | null>(
    (signal) => {
      if (members.length < 2 || viewMode === "aggregate") {
        return Promise.resolve(null);
      }
      if (lastAggregateSummaryRef.current !== null) {
        return Promise.resolve(lastAggregateSummaryRef.current.data);
      }
      return getPortfolioSummary({ viewMode: "aggregate", memberId: null }, signal);
    },
    [memberKey, viewMode === "aggregate" ? "aggregate" : "member"]
  );

  if (
    viewMode === "member" &&
    familySummary.status === "data" &&
    familySummary.data !== null
  ) {
    lastAggregateSummaryRef.current = { memberKey, data: familySummary.data };
  }

  const familySource =
    viewMode === "aggregate"
      ? summary
      : lastAggregateSummaryRef.current !== null
        ? {
            status: "data" as const,
            data: lastAggregateSummaryRef.current.data,
            retry: familySummary.retry,
          }
        : familySummary;

  const memberTotals = familySource.data?.member_totals ?? null;
  const familyStatus = members.length < 2 ? "data" : familySource.status;
  const familyRows: MemberValue[] | null =
    members.length < 2
      ? []
      : memberTotals === null
        ? null
        : members.flatMap((member) => {
            const match = memberTotals.find((item) => item.id === member.id);
            return match ? [{ id: member.id, name: member.name, value: match.value }] : [];
          });

  const showFamilyCard =
    members.length < 2 ||
    familyStatus !== "data" ||
    familyRows !== null;

  const importFor = viewMode === "member" ? memberId ?? undefined : undefined;

  const subtitle =
    viewMode === "member" && selectedMember
      ? `View and manage ${memberTitleName(selectedMember.name)}'s portfolio across asset classes.`
      : "View and manage your complete family portfolio across asset classes.";

  const isPageError =
    summary.status === "error" && allocation.status === "error";

  const isEmpty =
    summary.status === "data" &&
    summary.data !== null &&
    isEmptyPortfolio(summary.data);

  return (
    <PageLayout
      title="All Investments"
      subtitle={subtitle}
      search={
        <PageSearch
          pageKey="portfolio"
          noun="investments"
          total={0}
          matched={0}
          chipsAllowed={[]}
          jumpOnly
          userId={userId ?? null}
        />
      }
      actions={
        <button
          type="button"
          onClick={() => openImport(importFor)}
          className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--pos)] px-3.5 py-2 text-sm font-semibold text-white shadow-xs hover:opacity-90 cursor-pointer"
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          <span>Add Investment</span>
          <ChevronDown className="h-4 w-4" aria-hidden="true" />
        </button>
      }
    >
      <div className="flex flex-col gap-[18px]">
        {classes.status === "data" && <InvestmentsAssetRows data={classes.data} />}
        {isPageError ? (
          <div className="rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-8 text-center flex flex-col items-center max-w-md mx-auto my-8">
            <div className="h-10 w-10 rounded-full bg-[var(--warn-bg)] flex items-center justify-center text-[var(--warn-text)] mb-3">
              <TriangleAlert className="h-5 w-5" aria-hidden="true" />
            </div>
            <h3 className="text-lg font-semibold text-[var(--ui-text-default)]">
              Couldn't load your portfolio
            </h3>
            <p className="mt-1 text-sm text-[var(--ui-text-muted)]">
              There was a problem reaching our servers. Your data is safe — this is just a connection issue.
            </p>
            <button
              type="button"
              onClick={() => {
                summary.retry();
                allocation.retry();
              }}
              className="mt-4 inline-flex items-center justify-center rounded-lg border border-[var(--ui-divider)] bg-[var(--ui-surface)] px-4 py-2 text-sm font-medium text-[var(--ui-text-default)] hover:bg-[var(--ui-elevated)] cursor-pointer"
            >
              Retry
            </button>
          </div>
        ) : isEmpty ? (
          <div className="rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-8 text-center flex flex-col items-center max-w-md mx-auto my-8">
            <h3 className="text-lg font-semibold text-[var(--ui-text-default)]">
              Nothing here yet
            </h3>
            <p className="mt-2 text-sm text-[var(--ui-text-muted)]">
              Import your first CAS statement and your family's portfolio will show up here — total value, allocation, and gains, all in one place.
            </p>
            <button
              type="button"
              onClick={() => openImport(importFor)}
              className="mt-4 inline-flex items-center justify-center rounded-xl bg-[var(--pos)] px-4 py-2 text-sm font-semibold text-white shadow-xs hover:opacity-90 cursor-pointer"
            >
              Add your first investment
            </button>
          </div>
        ) : (
          <>
            <SummaryStrip
              status={summary.status}
              data={summary.data}
              seriesStatus={series.status}
              series={series.data}
              onRetry={summary.retry}
              onRetrySeries={series.retry}
            />
            <InstrumentAllocation
              status={allocation.status}
              data={allocation.data}
              onRetry={allocation.retry}
            />
            {showFamilyCard && (
              <FamilyMembers
                status={familyStatus}
                rows={familyRows}
                selectedId={viewMode === "member" ? memberId : null}
                onSelectMember={setMember}
                onShowFamily={setAggregate}
                onRetry={familySource.retry}
              />
            )}
            <QuickInsights
              status={insights.status}
              data={insights.data}
              onRetry={insights.retry}
            />
          </>
        )}
      </div>
    </PageLayout>
  );
}
