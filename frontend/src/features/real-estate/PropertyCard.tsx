import { formatDataDateParts } from "../../lib/dataDates";
import { formatCompactRupees, formatPercent } from "../../lib/format";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { SourceBadge } from "../assets-shared/SourceBadge";
import type { ValuationSource } from "../assets-shared/SourceBadge.props";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";
import type { PropertyView } from "./RealEstateDashboardPage.props";

const STALE_VALUE_MONTHS = 12;

export interface PropertyCardProps {
  property: PropertyView;
  asOf: string;
  onOpen: (id: string) => void;
  onAddRent: (id: string) => void;
  onUpdateValue: (id: string) => void;
}

function capitalize(value: string): string {
  if (!value) return value;
  const spaced = value.replace(/_/g, " ");
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

function isZeroOrNull(value: string | null): boolean {
  if (value === null) return true;
  const trimmed = value.trim();
  return trimmed === "" || /^0+(?:\.0+)?$/.test(trimmed);
}

function parseIsoParts(iso: string): { year: number; month: number; day: number } | null {
  const match = iso.trim().match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!match) return null;
  return {
    year: Number(match[1]),
    month: Number(match[2]),
    day: Number(match[3]),
  };
}

function wholeMonthsBetween(fromIso: string, toIso: string): number {
  const from = parseIsoParts(fromIso);
  const to = parseIsoParts(toIso);
  if (!from || !to) return 0;
  let months = (to.year - from.year) * 12 + (to.month - from.month);
  if (to.day < from.day) {
    months -= 1;
  }
  return Math.max(0, months);
}

function isValuationSource(label: string): label is ValuationSource {
  return Object.prototype.hasOwnProperty.call(assetsSharedCopy.source, label);
}

export function PropertyCard({ property, asOf, onOpen, onAddRent, onUpdateValue }: PropertyCardProps) {
  const variant =
    property.possession_status === "under_construction"
      ? "under_construction"
      : property.group === "land"
        ? "plot"
        : property.occupancy === "vacant"
          ? "vacant"
          : "standard";

  const groupLabel = copy.groupLabels[property.group] ?? capitalize(property.group);
  const typeLabel = copy.typeLabels[property.type] ?? capitalize(property.type);

  const badge =
    variant === "under_construction"
      ? { label: copy.badges.underConstruction, tone: "bg-[var(--info-bg)] text-[var(--info-text)]" }
      : variant === "plot"
        ? { label: copy.badges.land, tone: "bg-[var(--ui-card)] text-[var(--ui-text-muted)]" }
        : variant === "vacant"
          ? { label: copy.badges.vacant, tone: "bg-[var(--warn-bg)] text-[var(--warn-text)]" }
          : property.occupancy === "rented"
            ? { label: copy.badges.rented, tone: "bg-[var(--ui-card)] text-[var(--ui-text-muted)]" }
            : property.occupancy === "self_occupied"
              ? { label: copy.badges.selfOccupied, tone: "bg-[var(--ui-card)] text-[var(--ui-text-muted)]" }
              : { label: capitalize(property.occupancy), tone: "bg-[var(--ui-card)] text-[var(--ui-text-muted)]" };

  const staleMonths = variant === "under_construction" ? 0 : wholeMonthsBetween(property.as_of, asOf);
  const isStale = variant !== "under_construction" && staleMonths > STALE_VALUE_MONTHS;
  const formattedDate = formatDataDateParts("propertyValue", property.as_of)?.value ?? "—";

  const growthText =
    property.performance_eligible && property.appreciation_pct !== null
      ? formatPercent(property.appreciation_pct, { digits: 1 })
      : copy.missingDash;

  const netValueText =
    property.net_value !== null ? formatCompactRupees(property.net_value) : copy.missingDash;

  return (
    <div
      data-testid="re-property-card"
      onClick={() => onOpen(property.id)}
      className="flex cursor-pointer flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)] transition-colors hover:border-[var(--ui-border-hover)]"
    >
      <div>
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <button
              type="button"
              className="text-left font-heading text-sm font-semibold text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {property.name}
            </button>
            <div className="mt-0.5 font-body text-xs text-[var(--ui-text-muted)]">
              {`${groupLabel} · ${typeLabel}`}
            </div>
          </div>
          <span
            className={
              "inline-flex shrink-0 items-center whitespace-nowrap rounded-full px-2.5 py-0.5 font-heading text-xs font-semibold " +
              badge.tone
            }
          >
            {badge.label}
          </span>
        </div>

        <div
          data-testid="re-property-value"
          className="mt-3 font-heading text-xl font-semibold text-[var(--ui-text)]"
        >
          {property.current_value === null ? "—" : formatCompactRupees(property.current_value)}
        </div>

        <div className="mt-1 flex flex-wrap items-center gap-1.5 font-body text-xs text-[var(--ui-text-muted)]">
          {variant === "under_construction" ? (
            <span className="inline-flex items-center rounded-full bg-[var(--ui-card)] px-2.5 py-0.5 font-heading text-xs font-semibold text-[var(--ui-text-muted)]">
              {property.source_label === "payments_so_far"
                ? copy.amountPaid
                : capitalize(property.source_label)}
            </span>
          ) : (
            <>
              {isValuationSource(property.source_label) ? (
                <SourceBadge source={property.source_label} />
              ) : (
                <span className="inline-flex items-center rounded-full bg-[var(--ui-card)] px-2.5 py-0.5 font-heading text-xs font-semibold text-[var(--ui-text-muted)]">
                  {property.source_label === "payments_so_far"
                    ? copy.amountPaid
                    : capitalize(property.source_label)}
                </span>
              )}
              {formattedDate && <span>{`· ${formattedDate}`}</span>}
            </>
          )}
        </div>

        {isStale && (
          <div
            data-testid="re-property-stale"
            className="mt-2 inline-flex max-w-full items-center gap-1.5 whitespace-nowrap rounded-full bg-[var(--warn-bg)] px-2.5 py-0.5 font-body text-xs font-medium text-[var(--warn-text)]"
          >
            <span>{copy.staleValue(staleMonths)}</span>
            <span aria-hidden="true">·</span>
            <button
              type="button"
              onClick={e => {
                e.stopPropagation();
                onUpdateValue(property.id);
              }}
              className="font-semibold underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {copy.update}
            </button>
          </div>
        )}
      </div>

      <div className="mt-3 space-y-1.5 pt-1 font-body text-xs">
        {variant === "under_construction" && (
          <>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.growth}</span>
              <span data-testid="re-property-growth" className="font-semibold text-[var(--ui-text)]">
                {copy.missingDash}
              </span>
            </div>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.yield}</span>
              <span data-testid="re-property-yield" className="font-semibold text-[var(--ui-text)]">
                {copy.missingDash}
              </span>
            </div>
            <p className="pt-1 text-[var(--ui-text-muted)]">{copy.afterPossession}</p>
          </>
        )}

        {variant === "plot" && (
          <>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.growth}</span>
              <span data-testid="re-property-growth" className="font-semibold text-[var(--pos-text)]">
                {growthText}
              </span>
            </div>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.rent}</span>
              <span className="font-semibold text-[var(--ui-text)]">{copy.leaseOptional}</span>
            </div>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.netValue}</span>
              <span data-testid="re-property-net-value" className="font-semibold text-[var(--ui-text)]">
                {netValueText}
              </span>
            </div>
          </>
        )}

        {variant === "vacant" && (
          <>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.rent}</span>
              <button
                type="button"
                onClick={e => {
                  e.stopPropagation();
                  onAddRent(property.id);
                }}
                className="font-semibold text-[var(--ui-text)] hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              >
                {copy.notRented}
              </button>
            </div>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.loan}</span>
              <span data-testid="re-property-loan" className="font-semibold text-[var(--ui-text)]">
                {isZeroOrNull(property.loans) ? copy.loanNone : formatCompactRupees(property.loans)}
              </span>
            </div>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.netValue}</span>
              <span data-testid="re-property-net-value" className="font-semibold text-[var(--ui-text)]">
                {netValueText}
              </span>
            </div>
          </>
        )}

        {variant === "standard" && (
          <>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.growth}</span>
              <span data-testid="re-property-growth" className="font-semibold text-[var(--pos-text)]">
                {growthText}
              </span>
            </div>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.rentPerYear}</span>
              <span data-testid="re-property-yield" className="font-semibold text-[var(--ui-text)]">
                {isZeroOrNull(property.annual_rent) ? copy.missingDash : formatCompactRupees(property.annual_rent)}
              </span>
            </div>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.loan}</span>
              <span data-testid="re-property-loan" className="font-semibold text-[var(--ui-text)]">
                {isZeroOrNull(property.loans) ? copy.loanNone : formatCompactRupees(property.loans)}
              </span>
            </div>
            <div className="flex items-center justify-between text-[var(--ui-text-muted)]">
              <span>{copy.netValue}</span>
              <span data-testid="re-property-net-value" className="font-semibold text-[var(--ui-text)]">
                {netValueText}
              </span>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
