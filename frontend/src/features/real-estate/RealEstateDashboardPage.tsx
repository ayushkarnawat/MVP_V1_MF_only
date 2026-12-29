import { useState } from "react";
import { PageLayout } from "../../shell/layout/PageLayout";
import { PropertyCard } from "./PropertyCard";
import { realEstateCopy } from "./realEstateCopy";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";
import type { DashboardData, GrowthData } from "./RealEstateDashboardPage.props";
import { RealEstateEmptyState } from "./RealEstateEmptyState";
import { RealEstateGrowthChart } from "./RealEstateGrowthChart";
import { RealEstateTiles } from "./RealEstateTiles";

export interface RealEstateDashboardPageProps {
  data: DashboardData | null;
  growth: GrowthData | null;
  status?: "loading" | "error";
  onRetry?: () => void;
  onAddProperty: () => void;
  onOpenProperty: (id: string) => void;
}

export function RealEstateDashboardPage({
  data,
  growth,
  status,
  onRetry,
  onAddProperty,
  onOpenProperty,
}: RealEstateDashboardPageProps) {
  const [basis, setBasis] = useState<"gross" | "net">("net");

  const addButton = (
    <button
      type="button"
      data-mira-card="property-add"
      onClick={onAddProperty}
      className="inline-flex items-center justify-center gap-1.5 rounded-[var(--radius-md)] bg-[var(--pos)] px-4 py-2 font-heading text-sm font-semibold text-[var(--ui-on-green)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
    >
      <svg
        viewBox="0 0 24 24"
        width="14"
        height="14"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M12 5v14M5 12h14" />
      </svg>
      {realEstateCopy.add}
    </button>
  );

  if (status === "loading") {
    return (
      <PageLayout title={realEstateCopy.title} subtitle={copy.subtitle} actions={addButton}>
        <div
          data-testid="re-dashboard-loading"
          role="status"
          className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-6 font-body text-sm text-[var(--ui-text-muted)]"
        >
          {copy.loadingText}
        </div>
      </PageLayout>
    );
  }

  if (status === "error") {
    return (
      <PageLayout title={realEstateCopy.title} subtitle={copy.subtitle} actions={addButton}>
        <div
          data-testid="re-dashboard-error"
          role="alert"
          className="flex flex-wrap items-center justify-between gap-4 rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-6"
        >
          <span className="font-body text-sm text-[var(--neg-text)]">{copy.errorText}</span>
          <button
            type="button"
            onClick={onRetry}
            className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-card)] px-4 py-2 font-heading text-sm font-semibold text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            {copy.retry}
          </button>
        </div>
      </PageLayout>
    );
  }

  if (!data || data.properties.length === 0) {
    return (
      <PageLayout title={realEstateCopy.title} subtitle={copy.emptySubtitle} actions={addButton}>
        <RealEstateEmptyState onAddProperty={onAddProperty} />
      </PageLayout>
    );
  }

  const readyActions = (
    <div className="flex flex-wrap items-center gap-2">
      <div className="inline-flex rounded-full border border-[var(--ui-border)] bg-[var(--ui-card)] p-0.5">
        <button
          type="button"
          aria-pressed={basis === "gross"}
          onClick={() => setBasis("gross")}
          className={
            "rounded-full px-3 py-1 font-heading text-xs font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] " +
            (basis === "gross"
              ? "bg-[var(--ui-elevated)] text-[var(--ui-text)] shadow-[var(--shadow-sm)]"
              : "text-[var(--ui-text-muted)]")
          }
        >
          {copy.switchGross}
        </button>
        <button
          type="button"
          aria-pressed={basis === "net"}
          onClick={() => setBasis("net")}
          className={
            "rounded-full px-3 py-1 font-heading text-xs font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] " +
            (basis === "net"
              ? "bg-[var(--ui-elevated)] text-[var(--ui-text)] shadow-[var(--shadow-sm)]"
              : "text-[var(--ui-text-muted)]")
          }
        >
          {copy.switchNet}
        </button>
      </div>
      {addButton}
    </div>
  );

  return (
    <PageLayout title={realEstateCopy.title} subtitle={copy.subtitle} actions={readyActions}>
      <RealEstateTiles tiles={data.tiles} />

      <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-heading text-base font-semibold text-[var(--ui-text)]">
            {copy.propertiesHeading}
          </h2>
          <div data-testid="re-dashboard-filters" className="flex flex-wrap items-center gap-2">
            {[
              { label: copy.filterGroup, defaultValue: "all" },
              { label: copy.filterUse, defaultValue: "all" },
              { label: copy.filterSort, defaultValue: "value" },
            ].map(filter => (
              <span key={filter.label} className="relative inline-flex items-center">
                <select
                  aria-label={filter.label}
                  defaultValue={filter.defaultValue}
                  className="rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] py-1 pl-2.5 pr-6 font-body text-xs text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                >
                  <option value={filter.defaultValue}>{filter.label}</option>
                </select>
                <svg
                  viewBox="0 0 16 16"
                  width="12"
                  height="12"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                  className="pointer-events-none absolute right-2 text-[var(--ui-text-muted)]"
                >
                  <path d="M4 6l4 4 4-4" />
                </svg>
              </span>
            ))}
          </div>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {data.properties.map((property, index) => (
            <PropertyCard
              key={`${property.id}-${index}`}
              property={property}
              asOf={data.as_of}
              onOpen={onOpenProperty}
              onAddRent={onOpenProperty}
              onUpdateValue={onOpenProperty}
            />
          ))}
        </div>
      </section>

      {growth ? (
        <div data-testid="re-dashboard-growth" className="min-w-0">
          <RealEstateGrowthChart data={growth} />
        </div>
      ) : null}

      <p className="border-t border-[var(--ui-divider)] pt-3 font-body text-xs text-[var(--ui-text-muted)]">
        {realEstateCopy.disclaimer}
      </p>
    </PageLayout>
  );
}
