import { formatDate, formatPercent } from "@/lib/format";
import { exploreSchemeFactsCopy as copy } from "../exploreCopy";
import type { ExitLoadSlab } from "../types";
import type { ExitLoadSlabsProps } from "./ExitLoadSlabs.props";

function isZeroDecimal(pct: string): boolean {
  return /^[+-]?0+(?:\.0+)?$/.test(pct.trim());
}

function formatRedeemedLabel(slabs: ExitLoadSlab[], index: number): string {
  const slab = slabs[index];
  if (slabs.length === 1 && slab.days_max === null) {
    return copy.anyTime;
  }
  if (slab.days_max !== null) {
    // 0 % 365 === 0, so a zero-day slab must skip the whole-years wording ("Within 0 years").
    if (slab.days_max > 0 && slab.days_max % 365 === 0) {
      const years = slab.days_max / 365;
      return years === 1
        ? copy.withinYear
        : copy.withinYears.replace("{n}", String(years));
    }
    return copy.withinDays.replace("{n}", String(slab.days_max));
  }
  const prevDays = index > 0 ? slabs[index - 1].days_max : null;
  if (prevDays !== null) {
    if (prevDays > 0 && prevDays % 365 === 0) {
      const years = prevDays / 365;
      return years === 1
        ? copy.afterYear
        : copy.afterYears.replace("{n}", String(years));
    }
    return copy.afterDays.replace("{n}", String(prevDays));
  }
  return copy.anyTime;
}

export function ExitLoadSlabs({ exitLoad }: ExitLoadSlabsProps) {
  const knownValue = exitLoad.state === "known" && exitLoad.value !== null ? exitLoad.value : null;
  const slabs = knownValue ? knownValue.slabs : [];
  const effective = knownValue ? knownValue.effective : null;

  return (
    <section
      data-testid="ex-facts-exit"
      style={{
        background: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        display: "grid",
        gap: "var(--space-3)",
        fontFamily: "var(--font-body)",
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "baseline",
          gap: "var(--space-2)",
        }}
      >
        <h2
          style={{
            margin: 0,
            fontFamily: "var(--type-h2-font)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
            color: "var(--ui-text)",
          }}
        >
          {copy.exitTitle}
        </h2>
        {effective !== null && (
          <span
            data-testid="ex-facts-exit-effective"
            style={{
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.effective.replace("{date}", formatDate(effective))}
          </span>
        )}
      </div>

      {slabs.length > 0 ? (
        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
          }}
        >
          <thead>
            <tr>
              <th
                scope="col"
                style={{
                  textAlign: "left",
                  fontWeight: "var(--type-display-weight)",
                  color: "var(--ui-text-muted)",
                  paddingBottom: "var(--space-2)",
                  borderBottom: "1px solid var(--ui-divider)",
                }}
              >
                {copy.exitColumns.redeemed}
              </th>
              <th
                scope="col"
                style={{
                  textAlign: "right",
                  fontWeight: "var(--type-display-weight)",
                  color: "var(--ui-text-muted)",
                  paddingBottom: "var(--space-2)",
                  borderBottom: "1px solid var(--ui-divider)",
                }}
              >
                {copy.exitColumns.load}
              </th>
            </tr>
          </thead>
          <tbody>
            {slabs.map((slab, index) => {
              const rowBorder =
                index < slabs.length - 1 ? "1px solid var(--ui-divider)" : undefined;
              const loadText = isZeroDecimal(slab.pct)
                ? copy.exitNil
                : formatPercent(slab.pct, { digits: 2 });
              return (
                <tr key={index} data-testid="ex-facts-exit-row">
                  <td
                    style={{
                      color: "var(--ui-text)",
                      paddingTop: "var(--space-2)",
                      paddingBottom: "var(--space-2)",
                      borderBottom: rowBorder,
                    }}
                  >
                    {formatRedeemedLabel(slabs, index)}
                  </td>
                  <td
                    style={{
                      textAlign: "right",
                      fontVariantNumeric: "tabular-nums",
                      color: "var(--ui-text)",
                      paddingTop: "var(--space-2)",
                      paddingBottom: "var(--space-2)",
                      borderBottom: rowBorder,
                    }}
                  >
                    {loadText}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      ) : (
        <p
          data-testid="ex-facts-exit-unknown"
          style={{
            margin: 0,
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.exitUnknown}
        </p>
      )}
    </section>
  );
}
