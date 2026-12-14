import { useEffect, useRef } from "react";
import { formatPercent } from "@/lib/format";
import { exploreScreenerPageCopy as copy, exploreScreenerCopy as filters } from "../exploreCopy";
import { formatCrore } from "../exploreFormat";
import type { ScreenerFilterValues } from "../screenerFilters";
import type { AppliedFiltersProps } from "./AppliedFilters.props";

type ChipItem = {
  key: keyof ScreenerFilterValues;
  label: string;
};

function riskLabel(risk: NonNullable<ScreenerFilterValues["risk"]>): string {
  if (risk === "low") return filters.riskLow;
  if (risk === "moderate") return filters.riskModerate;
  return filters.riskHigh;
}

export function AppliedFilters({
  values,
  categories,
  amcs,
  total,
  onChange,
}: AppliedFiltersProps) {
  const countRef = useRef<HTMLSpanElement | null>(null);
  const buttonRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const pendingFocusIndexRef = useRef<number | null>(null);

  const chips: ChipItem[] = [];
  if (values.category !== null) {
    const label = categories.find((c) => c.value === values.category)?.label ?? values.category;
    chips.push({ key: "category", label });
  }
  if (values.amc !== null) {
    const label = amcs.find((a) => a.value === values.amc)?.label ?? values.amc;
    chips.push({ key: "amc", label });
  }
  if (values.sizeMin !== null) {
    chips.push({
      key: "sizeMin",
      label: copy.chipSize.replace("{x}", formatCrore(values.sizeMin)),
    });
  }
  if (values.costMax !== null) {
    chips.push({
      key: "costMax",
      label: copy.chipCost.replace(
        "{x}",
        formatPercent(values.costMax, { digits: 1 }).replace("%", ""),
      ),
    });
  }
  if (values.ret3yMin !== null) {
    chips.push({
      key: "ret3yMin",
      label: copy.chipReturn.replace(
        "{x}",
        formatPercent(values.ret3yMin, { digits: 0 }).replace("%", ""),
      ),
    });
  }
  if (values.risk !== null) {
    chips.push({
      key: "risk",
      label: copy.chipRisk.replace("{band}", riskLabel(values.risk)),
    });
  }
  if (values.historyMin !== null) {
    chips.push({
      key: "historyMin",
      label: copy.chipHistory.replace("{label}", filters.historyValue(values.historyMin)),
    });
  }

  const chipCount = chips.length;
  // Keyed on the chip count so an unrelated re-render (e.g. the total arriving) cannot
  // consume the pending focus before the removed chip has actually left the list.
  useEffect(() => {
    if (pendingFocusIndexRef.current === null) return;
    const targetIndex = pendingFocusIndexRef.current;
    pendingFocusIndexRef.current = null;
    if (chipCount > 0) {
      buttonRefs.current[Math.min(targetIndex, chipCount - 1)]?.focus();
    } else {
      countRef.current?.focus();
    }
  }, [chipCount]);

  const handleRemove = (key: keyof ScreenerFilterValues, index: number) => {
    pendingFocusIndexRef.current = index;
    onChange({ ...values, [key]: null });
  };

  const countText =
    total === null
      ? ""
      : total === 1
        ? copy.matchCountOne
        : copy.matchCount.replace("{n}", String(total));

  return (
    <div
      style={{
        display: "flex",
        flexWrap: "wrap",
        alignItems: "center",
        gap: "var(--space-2)",
      }}
    >
      <span
        ref={countRef}
        role="status"
        tabIndex={-1}
        data-testid="ex-screen-count"
        style={{
          fontFamily: "var(--font-body)",
          fontSize: "var(--type-body-size)",
          fontWeight: "var(--type-body-medium-weight)",
          color: "var(--ui-text)",
        }}
      >
        {countText}
      </span>
      {chips.length > 0 && (
        <div
          role="group"
          aria-label={copy.appliedLabel}
          data-testid="ex-screen-chips"
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "var(--space-2)",
          }}
        >
          {chips.map((chip, index) => (
            <span
              key={chip.key}
              data-testid="ex-screen-chip"
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "var(--space-1)",
                padding: "var(--space-1) var(--space-2)",
                borderRadius: "999px",
                background: "var(--pos-bg)",
                color: "var(--pos-text)",
                fontFamily: "var(--font-body)",
                fontSize: "var(--type-caption-size)",
                fontWeight: "var(--type-body-medium-weight)",
                lineHeight: "var(--type-caption-line-height)",
              }}
            >
              <span>{chip.label}</span>
              <button
                type="button"
                ref={(el) => {
                  buttonRefs.current[index] = el;
                }}
                data-testid="ex-screen-chip-remove"
                aria-label={copy.removeFilter.replace("{name}", chip.label)}
                onClick={() => handleRemove(chip.key, index)}
                className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  background: "transparent",
                  color: "inherit",
                  border: "none",
                  padding: 0,
                  cursor: "pointer",
                  font: "inherit",
                  borderRadius: "50%",
                }}
              >
                ×
              </button>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
