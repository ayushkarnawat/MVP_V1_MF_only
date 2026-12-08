import { useId } from "react";
import { exploreAllocationCopy as copy } from "../exploreCopy";
import { formatPoints } from "../exploreFormat";
import type { SectorMonths } from "../types";
import { monthLabel } from "./MonthPicker";
import type { SectorRotationProps } from "./SectorRotation.props";

const MONTH_WINDOWS: readonly SectorMonths[] = [12, 24, 36];

function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
}

export function SectorRotation({ rotation, months, onMonths }: SectorRotationProps) {
  const headingId = useId();

  return (
    <figure
      data-testid="ex-sector-rotation"
      className="border border-[var(--ui-border)]"
      style={{
        margin: 0,
        background: "var(--ui-elevated)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
        display: "flex",
        flexDirection: "column",
        gap: "var(--space-3)",
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "var(--space-2)",
        }}
      >
        <div style={{ display: "flex", alignItems: "baseline", gap: "var(--space-2)", flexWrap: "wrap" }}>
          <h3
            id={headingId}
            style={{
              margin: 0,
              fontFamily: "var(--font-display)",
              fontSize: "var(--type-h2-size)",
              fontWeight: "var(--type-h2-weight)",
              color: "var(--ui-text)",
            }}
          >
            {copy.rotationTitle}
          </h3>
          <span style={{ fontSize: "var(--type-caption-size)", color: "var(--ui-text-muted)" }}>
            {fill(copy.rotationSub, { n: months })}
          </span>
        </div>

        <div
          data-testid="ex-sector-rotation-months"
          role="group"
          aria-labelledby={headingId}
          style={{ display: "flex", gap: "var(--space-1)" }}
        >
          {MONTH_WINDOWS.map((option) => {
            const pressed = months === option;
            return (
              <button
                key={option}
                type="button"
                aria-pressed={pressed}
                onClick={() => onMonths(option)}
                className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
                style={{
                  padding: "var(--space-1) var(--space-2)",
                  borderRadius: "var(--radius-sm)",
                  border: "1px solid var(--ui-border)",
                  background: pressed ? "var(--ui-card)" : "transparent",
                  color: pressed ? "var(--ui-text)" : "var(--ui-text-muted)",
                  fontFamily: "var(--font-body)",
                  fontSize: "var(--type-caption-size)",
                  fontWeight: pressed ? "var(--type-body-medium-weight)" : "var(--type-caption-weight)",
                  cursor: "pointer",
                }}
              >
                {copy.monthsOptions[option]}
              </button>
            );
          })}
        </div>
      </div>

      <div style={{ overflowX: "auto" }}>
        <div
          role="img"
          aria-label={copy.rotationChartName}
          style={{
            display: "grid",
            gridTemplateColumns: `minmax(var(--space-16), max-content) repeat(${rotation.months.length}, minmax(var(--space-6), 1fr))`,
            gap: "calc(var(--space-1) / 2)",
            alignItems: "center",
          }}
        >
          <span aria-hidden="true" />
          {rotation.months.map((month) => {
            const label = monthLabel(month);
            return (
              <span
                key={month}
                data-testid="ex-sector-rotation-head"
                aria-label={label}
                style={{
                  textAlign: "center",
                  fontSize: "var(--type-caption-size)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {label.slice(0, 1)}
              </span>
            );
          })}

          {rotation.sectors.map((row) => (
            <div
              key={row.sector}
              data-testid="ex-sector-rotation-row"
              data-sector={row.sector}
              style={{ display: "contents" }}
            >
              <span
                style={{
                  fontSize: "var(--type-caption-size)",
                  color: "var(--ui-text)",
                  paddingRight: "var(--space-2)",
                }}
              >
                {row.sector}
              </span>
              {row.changes.map((change, index) => {
                const month = rotation.months[index];
                const text = formatPoints(change, { digits: 0 });
                const tone = text.startsWith("+") ? "pos" : text.startsWith("-") ? "neg" : undefined;
                return (
                  <span
                    key={month}
                    data-testid="ex-sector-rotation-cell"
                    data-month={month}
                    data-tone={tone}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      minHeight: "var(--space-6)",
                      borderRadius: "calc(var(--space-1) / 2)",
                      fontSize: "var(--type-caption-size)",
                      fontWeight: tone ? "var(--type-body-medium-weight)" : "var(--type-caption-weight)",
                      background:
                        tone === "pos"
                          ? "var(--pos-bg)"
                          : tone === "neg"
                            ? "var(--neg-bg)"
                            : "var(--ui-card)",
                      color:
                        tone === "pos"
                          ? "var(--pos-text)"
                          : tone === "neg"
                            ? "var(--neg-text)"
                            : "var(--ui-text-muted)",
                    }}
                  >
                    {text}
                  </span>
                );
              })}
            </div>
          ))}
        </div>
      </div>

      <table className="sr-only">
        <caption>{copy.rotationChartName}</caption>
        <thead><tr><td />{rotation.months.map(month => <th key={month} scope="col">{monthLabel(month)}</th>)}</tr></thead>
        <tbody>{rotation.sectors.map(row => (
          <tr key={row.sector}>
            <th scope="row">{row.sector}</th>
            {row.changes.map((change, index) => <td key={rotation.months[index]}>{formatPoints(change, { digits: 0 })}</td>)}
          </tr>
        ))}</tbody>
      </table>
      <figcaption style={{ fontSize: "var(--type-caption-size)", color: "var(--ui-text-muted)" }}>
        {copy.rotationCaption}
      </figcaption>
    </figure>
  );
}
