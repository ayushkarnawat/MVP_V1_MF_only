import { formatPercent } from "@/lib/format";
import { exploreCopy, exploreOverviewExtrasCopy as copy } from "../exploreCopy";
import type { WhatChanged } from "../types";
import { monthLabel } from "./MonthPicker";
import type { WhatChangedStripProps } from "./WhatChangedStrip.props";

type ChangeLine = WhatChanged["lines"][number];
type Tone = "pos" | "neg" | "neutral";

const cardStyle = {
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
  display: "grid",
  gap: "var(--space-3)",
  fontFamily: "var(--font-body)",
} as const;

const headingStyle = {
  margin: 0,
  fontFamily: "var(--type-h2-font)",
  fontSize: "var(--type-body-size)",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text)",
} as const;

function formatLineText(line: ChangeLine): string {
  switch (line.key) {
    case "new_stocks":
      return line.count === 1
        ? copy.newStock
        : copy.newStocks.replace("{n}", String(line.count));
    case "exited_stocks":
      return line.count === 1
        ? copy.exitedStock
        : copy.exitedStocks.replace("{n}", String(line.count));
    case "sector":
      return (line.direction === "up" ? copy.sectorUp : copy.sectorDown).replace(
        "{sector}",
        line.sector,
      );
    case "manager": {
      if (line.direction === "same") return copy.managerSame;
      const parts: string[] = [copy.managerChanged];
      if (line.names_added.length > 0) {
        parts.push(copy.managerJoined.replace("{names}", line.names_added.join(", ")));
      }
      if (line.names_removed.length > 0) {
        parts.push(copy.managerLeft.replace("{names}", line.names_removed.join(", ")));
      }
      return parts.join(" ");
    }
    case "cost": {
      if (line.direction === "same") return copy.costSame;
      const template = line.direction === "up" ? copy.costUp : copy.costDown;
      return template
        .replace("{from}", formatPercent(line.from, { digits: 2 }))
        .replace("{to}", formatPercent(line.to, { digits: 2 }));
    }
  }
}

function lineTone(line: ChangeLine): Tone {
  if (line.key === "new_stocks" || line.key === "exited_stocks" || line.key === "sector") {
    return line.direction === "up" ? "pos" : "neg";
  }
  return "neutral";
}

/** Month-over-month summary strip of portfolio, sector, manager, and cost changes. */
export function WhatChangedStrip({ data }: WhatChangedStripProps) {
  if (data.status === "unavailable") {
    if (data.reason === "no_previous_month") {
      return (
        <section
          data-testid="ex-ov-changed"
          aria-label={exploreCopy.fund.whatChanged}
          style={cardStyle}
        >
          <h2 style={headingStyle}>{exploreCopy.fund.whatChanged}</h2>
          <p
            data-testid="ex-ov-changed-unavailable"
            style={{
              margin: 0,
              fontSize: "var(--type-body-size)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.noPreviousMonth}
          </p>
        </section>
      );
    }
    return null;
  }

  if (data.lines.length === 0) {
    return null;
  }

  return (
    <section
      data-testid="ex-ov-changed"
      aria-label={exploreCopy.fund.whatChanged}
      style={cardStyle}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "baseline",
          justifyContent: "space-between",
          gap: "var(--space-2)",
        }}
      >
        <h2 style={headingStyle}>{exploreCopy.fund.whatChanged}</h2>
        {data.month != null && data.previous_month != null && (
          <span
            data-testid="ex-ov-changed-compare"
            style={{
              fontSize: "var(--type-caption-size)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.compare
              .replace("{month}", monthLabel(data.month))
              .replace("{previous}", monthLabel(data.previous_month))}
          </span>
        )}
      </div>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: "var(--space-2)",
        }}
      >
        {data.lines.map((line, index) => {
          const tone = lineTone(line);
          return (
            <span
              key={`${line.key}-${line.direction}-${index}`}
              data-testid="ex-ov-changed-line"
              data-key={line.key}
              data-direction={line.direction}
              data-tone={tone}
              style={{
                borderRadius: "999px",
                padding: "var(--space-1) var(--space-2)",
                fontSize: "var(--type-caption-size)",
                fontWeight: "var(--type-body-medium-weight)",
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
              {formatLineText(line)}
            </span>
          );
        })}
      </div>
    </section>
  );
}
