import { useState } from "react";
import { Button } from "../../components/Button";
import { Skeleton } from "../../components/ui/skeleton";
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

export interface GoldDashboardPageProps {
  data: GoldDashboardData | null;
  status?: GoldDashboardStatus;
  onAddGold: () => void;
  onImportStatement: () => void;
  onOpenHolding: (id: string) => void;
  onAddCost: () => void;
  onRetry: () => void;
}

export function GoldDashboardPage({
  data,
  status,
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
    <Button type="button" variant="primary" onClick={onAddGold}>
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

  const showFamilyTotal = typeFilter === "all" && data.scope === "combined";
  const sgbCount = data.holdings.filter((holding) => holding.gold_type === "sgb").length;

  return (
    <PageLayout
      title={goldCopy.title}
      subtitle={data.price ? <PriceSourceLine quote={data.price} /> : undefined}
      actions={addGoldAction}
    >
      {data.excluded_count > 0 && (
        <ReturnsFootnote
          count={data.excluded_count}
          value={data.excluded_value}
          onAddCost={onAddCost}
        />
      )}

      <GoldTiles tiles={data.tiles} holdingsCount={data.holdings.length} sgbCount={sgbCount} />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <GoldAllocationDonut typeSplit={filteredTypeSplit} />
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
          onOpenHolding={onOpenHolding}
        />
      </section>

      <GoldDisclaimer />
    </PageLayout>
  );
}
