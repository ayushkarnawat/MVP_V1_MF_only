import { goldDashboardCopy } from "./goldDashboardCopy";
import type { GoldFilterType } from "./goldDashboard.types";

export interface GoldFiltersProps {
  type: GoldFilterType;
  onTypeChange: (type: GoldFilterType) => void;
}

const FILTER_OPTIONS: ReadonlyArray<{ value: GoldFilterType; label: string }> = [
  { value: "all", label: goldDashboardCopy.filters.all },
  { value: "sgb", label: goldDashboardCopy.filters.sgb },
  { value: "etf", label: goldDashboardCopy.filters.etf },
  { value: "fund", label: goldDashboardCopy.filters.fund },
  { value: "physical", label: goldDashboardCopy.filters.physical },
];

export function GoldFilters({ type, onTypeChange }: GoldFiltersProps) {
  return (
    <div data-testid="gd-dashboard-filters" className="flex flex-wrap items-center gap-2">
      <span className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
        {goldDashboardCopy.filters.label}
      </span>
      <div className="flex flex-wrap items-center gap-1.5">
        {FILTER_OPTIONS.map((option) => {
          const isSelected = type === option.value;
          return (
            <button
              key={option.value}
              type="button"
              aria-pressed={isSelected}
              onClick={() => onTypeChange(option.value)}
              className={`rounded-full border px-3 py-1 text-[length:var(--type-caption-size)] font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
                isSelected
                  ? "border-transparent bg-[var(--ui-text)] text-[var(--ui-page)]"
                  : "border-[var(--ui-border)] bg-[var(--ui-card)] text-[var(--ui-text-muted)] hover:border-[var(--ui-border-hover)] hover:text-[var(--ui-text)]"
              }`}
            >
              {option.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
