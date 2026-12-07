import { formatNav } from "@/features/individual-fund/fundFormat";
import { formatPercent } from "@/lib/format";
import { exploreCopy as copy } from "../exploreCopy";
import { formatDate, formatRupees } from "../exploreFormat";
import type { OverviewResult } from "../types";

export type OverviewFacts = OverviewResult["facts"];

export interface FundFactsBandProps {
  facts: OverviewFacts;
  asOf: string;
}

function fullYearsBetween(startIso: string | null, endIso: string): number {
  if (!startIso) return 0;
  const start = new Date(`${startIso}T00:00:00Z`);
  const end = new Date(`${endIso}T00:00:00Z`);
  if (!Number.isFinite(start.getTime()) || !Number.isFinite(end.getTime())) return 0;
  let years = end.getUTCFullYear() - start.getUTCFullYear();
  const monthDiff = end.getUTCMonth() - start.getUTCMonth();
  if (monthDiff < 0 || (monthDiff === 0 && end.getUTCDate() < start.getUTCDate())) {
    years -= 1;
  }
  return Math.max(0, years);
}

export function FundFactsBand({ facts, asOf }: FundFactsBandProps) {
  const navValue = formatNav(facts.nav);
  const navDate = facts.nav_date ? formatDate(facts.nav_date) : "—";
  const sizeValue = facts.size != null ? formatRupees(facts.size) : "—";
  const costValue = facts.cost != null ? formatPercent(facts.cost, { digits: 2 }) : "—";
  const return3yValue =
    facts.return_3y_pct != null ? formatPercent(facts.return_3y_pct, { digits: 1 }) : null;
  const return3yNumber = facts.return_3y_pct != null ? Number(facts.return_3y_pct) : NaN;
  const return3yTone: "pos" | "neg" | undefined =
    return3yNumber > 0 ? "pos" : return3yNumber < 0 ? "neg" : undefined;
  const rangeValue =
    facts.high_52_week != null || facts.low_52_week != null
      ? `${formatNav(facts.high_52_week)} / ${formatNav(facts.low_52_week)}`
      : "—";
  const yearsShown = fullYearsBetween(facts.first_price_date, asOf);

  const tiles: Array<{ key: string; label: string; value: string; sub: string; tone?: "pos" | "neg" }> = [
    { key: "nav", label: copy.fund.nav, value: navValue, sub: navDate },
    { key: "size", label: copy.fund.size, value: sizeValue, sub: "" },
    { key: "cost", label: copy.fund.cost, value: costValue, sub: "" },
    {
      key: "return3y",
      label: copy.fund.return3y,
      value: return3yValue ?? "—",
      sub: "",
      tone: return3yTone,
    },
    { key: "range", label: copy.fund.range, value: rangeValue, sub: "" },
  ];

  return (
    <section
      data-testid="ex-fund-facts"
      aria-label={copy.fund.glance}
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
          justifyContent: "space-between",
          gap: "var(--space-2)",
        }}
      >
        <h2
          style={{
            margin: 0,
            fontFamily: "var(--type-h2-font)",
            fontSize: "var(--type-body-size)",
            fontWeight: "var(--type-h2-weight)",
            color: "var(--ui-text)",
          }}
        >
          {copy.fund.glance}
        </h2>
        <span
          style={{
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {formatDate(asOf)}
        </span>
      </div>

      <div
        className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5"
        style={{ gap: "var(--space-3)" }}
      >
        {tiles.map((tile) => (
          <div
            key={tile.key}
            style={{
              background: "var(--ui-card)",
              borderRadius: "var(--radius-md)",
              padding: "var(--space-3)",
              display: "grid",
              gap: "var(--space-1)",
            }}
          >
            <span
              style={{
                fontSize: "var(--type-caption-size)",
                color: "var(--ui-text-muted)",
                lineHeight: "var(--type-caption-line-height)",
              }}
            >
              {tile.label}
            </span>
            <span
              style={{
                fontFamily: "var(--type-data-large-font)",
                fontSize: "var(--type-data-large-size)",
                fontWeight: "var(--type-display-weight)",
                lineHeight: "var(--type-data-large-line-height)",
                color:
                  tile.tone === "pos"
                    ? "var(--pos-text)"
                    : tile.tone === "neg"
                      ? "var(--neg-text)"
                      : "var(--ui-text)",
                fontVariantNumeric: "tabular-nums",
              }}
            >
              {tile.value}
            </span>
            {tile.sub && (
              <span
                style={{
                  fontSize: "var(--type-caption-size)",
                  color: "var(--ui-text-muted)",
                  lineHeight: "var(--type-caption-line-height)",
                }}
              >
                {tile.sub}
              </span>
            )}
          </div>
        ))}
      </div>

      {facts.return_3y_pct == null && (
        <p
          data-testid="ex-state-too-new"
          style={{
            margin: 0,
            padding: "var(--space-2) var(--space-3)",
            background: "var(--ui-card)",
            borderRadius: "var(--radius-sm)",
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {yearsShown >= 1
            ? copy.states.tooNew.replace("{years}", String(yearsShown))
            : copy.states.underOneYear}
        </p>
      )}
    </section>
  );
}
