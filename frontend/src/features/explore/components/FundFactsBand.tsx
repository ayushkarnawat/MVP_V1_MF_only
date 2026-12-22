import { formatNav } from "@/features/individual-fund/fundFormat";
import { formatDataDateTail } from "@/lib/dataDates";
import { formatPercent } from "@/lib/format";
import { exploreCompareCopy, exploreCopy as copy, exploreGlanceCopy, explorePerformanceCopy } from "../exploreCopy";
import { formatDate, formatPoints, formatRupees, lakhToCrore } from "../exploreFormat";
import type {
  GlanceBenchmark,
  GlanceBenchmarkUnavailable,
  GlanceRank,
  GlanceRankUnavailable,
  OverviewResult,
} from "../types";
import type { FundFactsBandProps } from "./FundFactsBand.props";
import { monthLabel } from "./MonthPicker";

export type OverviewFacts = OverviewResult["facts"];

interface FactTile {
  key: string;
  label: string;
  value: string;
  sub: string;
  tone?: "pos" | "neg";
}

function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
}

function rankTile(rank: GlanceRank | GlanceRankUnavailable | null): FactTile | null {
  if (rank === null) return null;
  if (rank.status === "ready") {
    return {
      key: "rank",
      label: copy.fund.rank,
      value: fill(exploreGlanceCopy.rankValue, { rank: rank.rank, peers: rank.peers }),
      sub: exploreGlanceCopy.rankBasis,
    };
  }
  return {
    key: "rank",
    label: copy.fund.rank,
    value: "—",
    sub: exploreGlanceCopy.rankReasons[rank.reason],
  };
}

const BENCHMARK_UNAVAILABLE_REASONS: Record<GlanceBenchmarkUnavailable["reason"], string> = {
  no_category_benchmark: explorePerformanceCopy.benchmarkReasons.no_category_benchmark,
  benchmark_history_short: explorePerformanceCopy.benchmarkReasons.benchmark_history_short,
  history_under_3_years: exploreGlanceCopy.benchmarkReasons.history_under_3_years,
  no_prices: explorePerformanceCopy.unavailable.no_prices,
  benchmark_stale: explorePerformanceCopy.benchmarkReasons.benchmark_stale,
  price_data_invalid: explorePerformanceCopy.unavailable.no_prices,
  short_history: exploreGlanceCopy.benchmarkReasons.short_history,
};

function benchmarkSub(benchmark: GlanceBenchmark | GlanceBenchmarkUnavailable): string {
  if (benchmark.status === "unavailable") {
    return BENCHMARK_UNAVAILABLE_REASONS[benchmark.reason];
  }
  const signedPoints = formatPoints(benchmark.difference_pts, { digits: 1 });
  if (signedPoints.startsWith("+")) {
    return fill(exploreGlanceCopy.beatsBy, {
      pct: formatPercent(benchmark.difference_pts, { digits: 1 }),
    });
  }
  if (signedPoints.startsWith("-")) {
    const unsignedDiff = benchmark.difference_pts.startsWith("-")
      ? benchmark.difference_pts.slice(1)
      : benchmark.difference_pts;
    return fill(exploreGlanceCopy.trailsBy, {
      pct: formatPercent(unsignedDiff, { digits: 1 }),
    });
  }
  return exploreGlanceCopy.levelWith;
}

// Ten-times NAV uses string arithmetic (append "0" to whole-rupee digits), never Number() or * 10.
function navNote(nav: string | null): string {
  if (nav == null) return exploreGlanceCopy.navPriceNoteGeneric;
  const whole = formatRupees(nav);
  if (whole === "₹0" || whole === "—") return exploreGlanceCopy.navPriceNoteGeneric;
  const digits = whole.replace(/[₹,]/g, "");
  const tenTimes = formatRupees(`${digits}0`);
  return fill(exploreGlanceCopy.navPriceNote, { nav: whole, tenTimes });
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

export function FundFactsBand({ facts, asOf, glance }: FundFactsBandProps) {
  const navValue = formatNav(facts.nav);
  const navDate = facts.nav_date ? formatDate(facts.nav_date) : "—";
  const sizeCrore = lakhToCrore(facts.size);
  const sizeValue =
    sizeCrore !== null ? fill(exploreCompareCopy.sizeCr, { amount: formatRupees(sizeCrore) }) : "—";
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

  const maybeRankTile = glance ? rankTile(glance.category_rank) : null;
  const tiles: FactTile[] = [
    { key: "nav", label: copy.fund.nav, value: navValue, sub: navDate },
    { key: "size", label: copy.fund.size, value: sizeValue, sub: facts.size != null ? formatDataDateTail("fundSize", facts.size_date) : "" },
    { key: "cost", label: copy.fund.cost, value: costValue, sub: "" },
    ...(maybeRankTile ? [maybeRankTile] : []),
    {
      key: "return3y",
      label: copy.fund.return3y,
      value: return3yValue ?? "—",
      sub: "",
      tone: return3yTone,
    },
    ...(glance
      ? [
          {
            key: "riskometer",
            label: copy.fund.riskometer,
            value: glance.riskometer ?? "—",
            sub:
              glance.riskometer != null && glance.riskometer_as_of != null
                ? monthLabel(glance.riskometer_as_of)
                : "",
          },
        ]
      : []),
    { key: "range", label: copy.fund.range, value: rangeValue, sub: "" },
    ...(glance
      ? [
          {
            key: "min_sip",
            label: copy.fund.minimumSip,
            value: glance.min_sip != null ? formatRupees(glance.min_sip) : "—",
            sub:
              glance.min_lumpsum != null
                ? fill(exploreGlanceCopy.minSipLumpsum, {
                    amount: formatRupees(glance.min_lumpsum),
                  })
                : "",
          },
          {
            key: "benchmark",
            label: exploreGlanceCopy.benchmarkLabel,
            value: glance.benchmark.status === "ready" ? glance.benchmark.label : "—",
            sub: benchmarkSub(glance.benchmark),
          },
        ]
      : []),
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
          {/* The day of the newest price, not the day of the visit (owner, 22 Dec 2026). */}
          {facts.nav_date ? formatDate(facts.nav_date) : null}
        </span>
      </div>

      <p
        style={{
          margin: 0,
          padding: "var(--space-2) var(--space-3)",
          background: "var(--ui-card)",
          borderRadius: "var(--radius-sm)",
          fontSize: "var(--type-caption-size)",
          color: "var(--ui-text-muted)",
        }}
      >
        <span aria-hidden="true">ⓘ</span>{" "}
        <span data-testid="ex-fund-nav-note">{navNote(facts.nav)}</span>
      </p>

      <div
        className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5"
        style={{ gap: "var(--space-3)" }}
      >
        {tiles.map((tile) => (
          <div
            key={tile.key}
            data-testid="ex-fund-tile"
            data-key={tile.key}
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
              data-testid="ex-fund-tile-value"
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
                data-testid="ex-fund-tile-sub"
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
            ? (yearsShown === 1 ? copy.states.tooNew : copy.states.tooNewPlural).replace("{years}", String(yearsShown))
            : copy.states.underOneYear}
        </p>
      )}
    </section>
  );
}
