import { exploreNewsCopy as copy } from "../exploreCopy";
import type { UpdateFilterKind } from "../types";
import type { UpdateFiltersProps } from "./UpdateFilters.props";

type ChipKey = keyof typeof copy.chips;

export function UpdateFilters({ counts, value, onChange }: UpdateFiltersProps) {
  const chipKeys = Object.keys(copy.chips) as ChipKey[];

  return (
    <div
      role="group"
      aria-label={copy.filtersLabel}
      data-testid="ex-news-filters"
      style={{
        display: "flex",
        flexWrap: "wrap",
        gap: "var(--space-2)",
      }}
    >
      {chipKeys.map((kind) => {
        const isAll = kind === "all";
        const pressed = isAll ? value === null : value === kind;
        const isDisabled = !isAll && !pressed && counts[kind] === 0;

        const handleClick = () => {
          if (isDisabled || pressed) return;
          onChange(isAll ? null : (kind as UpdateFilterKind));
        };

        return (
          <button
            key={kind}
            type="button"
            data-testid="ex-news-chip"
            data-kind={kind}
            aria-pressed={pressed}
            aria-disabled={isDisabled ? "true" : undefined}
            onClick={handleClick}
            className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
            style={{
              padding: "var(--space-1) var(--space-3)",
              borderRadius: "999px",
              border: pressed
                ? "1px solid var(--ui-text)"
                : isDisabled
                  ? "1px solid var(--ui-disabled-border)"
                  : "1px solid var(--ui-border)",
              background: pressed ? "var(--ui-text)" : "var(--ui-elevated)",
              color: pressed
                ? "var(--ui-page)"
                : isDisabled
                  ? "var(--ui-disabled-text)"
                  : "var(--ui-text-muted)",
              fontFamily: "var(--type-caption-font)",
              fontSize: "var(--type-caption-size)",
              fontWeight: "var(--type-h1-weight)",
              lineHeight: "var(--type-caption-line-height)",
              cursor: isDisabled ? "not-allowed" : "pointer",
            }}
          >
            {copy.chips[kind]}
          </button>
        );
      })}
    </div>
  );
}
