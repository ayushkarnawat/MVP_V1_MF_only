import { useState, type ReactNode } from "react";
import { AlertTriangle, Plus } from "lucide-react";
import { Button } from "../../components/Button";
import { Skeleton } from "../../components/ui/skeleton";
import { formatDate } from "../../lib/format";
import { PageLayout } from "../../shell/layout/PageLayout";
import { PriceSourceLine } from "../assets-shared/PriceSourceLine";
import { ReturnsFootnote } from "../assets-shared/ReturnsFootnote";
import { GoldAllocationDonut } from "./GoldAllocationDonut";
import { GoldDisclaimer } from "./GoldDisclaimer";
import { GoldEmptyState } from "./GoldEmptyState";
import { GoldFilters } from "./GoldFilters";
import { GoldHoldingsTable } from "./GoldHoldingsTable";
import { GoldTiles } from "./GoldTiles";
import { goldCopy } from "./goldCopy";
import { goldDashboardCopy } from "./goldDashboardCopy";
import type {
  GoldDashboardData,
  GoldDashboardStatus,
  GoldFilterType,
} from "./goldDashboard.types";

export interface GoldStaleBannerProps {
  businessDays?: number;
  asOf?: string;
  onDetails?: () => void;
}

export interface GoldDashboardPageProps {
  data: GoldDashboardData | null;
  status?: GoldDashboardStatus;
  stale?: GoldStaleBannerProps;
  benchmarkSlot?: ReactNode;
  onAddGold: () => void;
  onImportStatement: () => void;
  onOpenHolding: (id: string) => void;
  onAddCost: () => void;
  onRetry: () => void;
}

export function GoldDashboardPage({
  data,
  status,
  stale,
  benchmarkSlot,
  onAddGold,
  onImportStatement,
  onOpenHolding,
  onAddCost,
  onRetry,
}: GoldDashboardPageProps) {
  const [typeFilter, setTypeFilter] = useState<GoldFilterType>("all");

  if (status === "loading") {
    return (
      <PageLayout title={goldCopy.title}>
        <div data-testid="gd-dashboard-loading" role="status" aria-busy="true" className="space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {goldCopy.tiles.map((tile) => (
              <Skeleton key={tile} className="h-24 w-full rounded-[var(--radius-md)]" />
            ))}
          </div>
          <Skeleton className="h-56 w-full rounded-[var(--radius-md)]" />
        </div>
      </PageLayout>
    );
  }

  if (status === "error" || !data) {
    return (
      <PageLayout title={goldCopy.title}>
        <div
          data-testid="gd-dashboard-error"
          role="alert"
          className="flex items-center justify-between gap-4 rounded-[var(--radius-md)] bg-[var(--neg-bg)] p-4 text-[length:var(--type-caption-size)] text-[var(--neg-text)]"
        >
          <span>{goldDashboardCopy.error.message}</span>
          <button
            type="button"
            onClick={onRetry}
            className="shrink-0 font-bold underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            {goldDashboardCopy.error.retry}
          </button>
        </div>
      </PageLayout>
    );
  }

  const addGoldAction = (
    <Button type="button" variant="primary" data-mira-card="gold-add" onClick={onAddGold}>
      <Plus aria-hidden="true" className="mr-1.5 h-3.5 w-3.5" />
      {goldCopy.add}
    </Button>
  );

  if (status === "empty" || data.holdings.length === 0) {
    return (
      <PageLayout title={goldCopy.title} actions={addGoldAction}>
        <GoldEmptyState onAddGold={onAddGold} onImportStatement={onImportStatement} />
      </PageLayout>
    );
  }

  const filteredHoldings =
    typeFilter === "all"
      ? data.holdings
      : data.holdings.filter((holding) => holding.gold_type === typeFilter);

  const filteredTypeSplit =
    typeFilter === "all"
      ? data.type_split
      : data.type_split.filter((entry) => entry.gold_type === typeFilter);

  const isMemberScope = data.scope !== "combined";
  const showFamilyTotal = typeFilter === "all" && !isMemberScope;
  const sgbCount = data.holdings.filter((holding) => holding.gold_type === "sgb").length;

  const isStale = Boolean(stale) || data.status === "stale";
  const staleDays = stale?.businessDays ?? data.price?.stale_business_days ?? 0;
  const staleAsOf = stale?.asOf ?? data.price?.as_of ?? data.as_of;
  const memberName = isMemberScope
    ? data.holdings.flatMap((h) => h.owners).find((o) => o.member_id === data.scope)?.name
    : undefined;
  const scopeSubtitle =
    isMemberScope || typeFilter !== "all"
      ? [
          memberName,
          typeFilter !== "all"
            ? `${goldDashboardCopy.filters[typeFilter]} ${goldDashboardCopy.memberScope.only}`
            : null,
          formatDate(data.as_of),
        ]
          .filter(Boolean)
          .join(" · ")
      : null;

  const subtitleNode =
    data.price || scopeSubtitle ? (
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
        {scopeSubtitle && <span>{scopeSubtitle}</span>}
        {data.price && <PriceSourceLine quote={data.price} />}
        {isStale && (
          <span className="text-[var(--warn-text)]">· {goldDashboardCopy.stale.feedDelayed}</span>
        )}
      </div>
    ) : undefined;

  return (
    <PageLayout title={goldCopy.title} subtitle={subtitleNode} actions={addGoldAction}>
      {isStale && (
        <div
          role="status"
          data-testid="gd-dashboard-stale-banner"
          className="flex items-start gap-2.5 rounded-[var(--radius-md)] border border-[var(--warn-border)] bg-[var(--warn-bg)] p-3 text-[length:var(--type-caption-size)] text-[var(--warn-text)]"
        >
          <AlertTriangle aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            {goldDashboardCopy.stale.banner
              .replace("{n}", String(staleDays))
              .replace("{date}", formatDate(staleAsOf))}
          </span>
          {stale?.onDetails && (
            <button
              type="button"
              onClick={stale.onDetails}
              className="ml-auto shrink-0 whitespace-nowrap font-bold focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {goldDashboardCopy.stale.details}
            </button>
          )}
        </div>
      )}

      <GoldTiles
        tiles={data.tiles}
        holdingsCount={data.holdings.length}
        sgbCount={sgbCount}
        asOf={data.price?.as_of ?? data.as_of}
        isMemberScope={isMemberScope}
      />

      {data.excluded_count > 0 && (
        <ReturnsFootnote
          count={data.excluded_count}
          value={data.excluded_value}
          onAddCost={onAddCost}
        />
      )}

      <div
        className={
          benchmarkSlot
            ? "grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1.55fr)_minmax(0,1fr)]"
            : "grid grid-cols-1 gap-4 lg:grid-cols-2"
        }
      >
        <GoldAllocationDonut typeSplit={filteredTypeSplit} />
        {benchmarkSlot}
      </div>

      <section className="space-y-4 rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-heading text-base font-bold text-[var(--ui-text)]">
            {goldDashboardCopy.holdingsHeading}
          </h2>
          <GoldFilters type={typeFilter} onTypeChange={setTypeFilter} />
        </div>

        <GoldHoldingsTable
          holdings={filteredHoldings}
          tiles={data.tiles}
          showFamilyTotal={showFamilyTotal}
          isStale={isStale}
          onOpenHolding={onOpenHolding}
        />
      </section>

      <GoldDisclaimer />
    </PageLayout>
  );
}
