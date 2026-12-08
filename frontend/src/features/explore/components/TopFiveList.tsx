import { useId } from "react";
import { Link } from "react-router";
import { SchemeLogo } from "@/components/SchemeLogo";
import { Segmented, type SegmentedOption } from "@/features/individual-fund/components/Segmented";
import { formatPercent } from "@/lib/format";
import { exploreHomeV3Copy as copy } from "../exploreCopy";
import { formatDate } from "../exploreFormat";
import type { ExploreMeasure, ListFundRow } from "../types";
import { EmptyState } from "./EmptyState";
import { HeldBadge } from "./HeldBadge";
import type { TopFiveListProps } from "./TopFiveList.props";

const MEASURE_OPTIONS: readonly SegmentedOption<ExploreMeasure>[] = [
  { value: "ret_3y", label: copy.measure3y },
  { value: "ret_1y", label: copy.measure1y },
  { value: "ret_5y", label: copy.measure5y },
  { value: "risk_adjusted", label: copy.measureRisk },
];

const CRITERION_BY_MEASURE: Record<ExploreMeasure, string> = {
  ret_3y: copy.criterion3y,
  ret_1y: copy.criterion1y,
  ret_5y: copy.criterion5y,
  risk_adjusted: copy.criterionRisk,
};

const EMPTY_YEARS_BY_MEASURE: Record<ExploreMeasure, string> = {
  ret_3y: "3 years",
  ret_1y: "1 year",
  ret_5y: "5 years",
  risk_adjusted: "3 years",
};

function formatRiskAdjusted(value: string | null): string {
  if (value == null) return "—";
  const trimmed = value.trim();
  const match = trimmed.match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return "—";
  const sign = match[1] === "-" ? "-" : "";
  const intPart = match[2];
  const frac = (match[3] ?? "").padEnd(2, "0").slice(0, 2);
  return `${sign}${intPart}.${frac}`;
}

function measureValue(row: ListFundRow, measure: ExploreMeasure): { text: string; raw: string | null } {
  if (measure === "risk_adjusted") {
    return { text: formatRiskAdjusted(row.sharpe_3y), raw: row.sharpe_3y };
  }
  const raw = row[measure];
  return { text: formatPercent(raw), raw };
}

function valueColor(raw: string | null): string {
  if (raw == null) return "var(--ui-text-muted)";
  return raw.trim().startsWith("-") ? "var(--neg-text)" : "var(--pos-text)";
}

function footnoteText(
  measure: ExploreMeasure,
  formattedDate: string,
  averageRet3y: string | null,
): string {
  if (measure === "ret_1y") return copy.footnote1y.replace("{date}", formattedDate);
  if (measure === "ret_5y") return copy.footnote5y.replace("{date}", formattedDate);
  if (measure === "risk_adjusted") return copy.footnoteRisk.replace("{date}", formattedDate);
  return copy.footnote
    .replace("{date}", formattedDate)
    .replace("{average}", formatPercent(averageRet3y));
}

export function TopFiveList({
  category,
  measure,
  onMeasure,
  asOf,
  busy = false,
}: TopFiveListProps & { busy?: boolean }) {
  const headingId = useId();
  const [headingPrefix, headingSuffix] = copy.heading.split("{category}");
  const criterion = CRITERION_BY_MEASURE[measure];
  const formattedDate = asOf ? formatDate(asOf) : "—";
  const showIndexNote = category.notes.includes("index_fund");

  return (
    <section
      data-testid="ex-home-top5"
      aria-labelledby={headingId}
      aria-busy={busy || undefined}
      style={{
        display: "grid",
        gap: "var(--space-3)",
        alignContent: "start",
        padding: "var(--space-4)",
        borderRadius: "var(--radius-lg)",
        border: "1px solid var(--ui-border)",
        background: "var(--ui-elevated)",
        color: "var(--ui-text)",
        fontFamily: "var(--type-body-font)",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "var(--space-2)",
          flexWrap: "wrap",
        }}
      >
        <h3
          id={headingId}
          data-testid="ex-home-top5-heading"
          style={{
            margin: 0,
            fontFamily: "var(--type-h2-font)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
            color: "var(--ui-text)",
          }}
        >
          {headingPrefix}
          <Link
            data-testid="ex-home-top5-link"
            to={`/explore/categories/${category.key}`}
            className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
            style={{ color: "inherit", textDecoration: "underline" }}
          >
            {category.name}
          </Link>
          {headingSuffix.replace("{criterion}", criterion)}
        </h3>
        <Segmented
          label={criterion}
          options={MEASURE_OPTIONS}
          value={measure}
          onChange={onMeasure}
          optionTestId="ex-home-measure"
        />
      </div>

      {category.top_funds.length === 0 ? (
        <div data-testid="ex-home-empty">
          <EmptyState
            title={copy.emptyCategory.replace("{years}", EMPTY_YEARS_BY_MEASURE[measure])}
            description=""
          />
        </div>
      ) : (
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <tbody>
            {category.top_funds.map((row, index) => {
              const { text, raw } = measureValue(row, measure);
              return (
                <tr
                  key={row.scheme_id}
                  data-testid="ex-home-top5-row"
                  style={{ borderBottom: "1px solid var(--ui-divider)" }}
                >
                  <td
                    style={{
                      padding: "var(--space-2) var(--space-1)",
                      fontSize: "var(--type-caption-size)",
                      color: "var(--ui-text-muted)",
                      width: "var(--space-6)",
                    }}
                  >
                    {index + 1}
                  </td>
                  <td style={{ padding: "var(--space-2) var(--space-1)" }}>
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "var(--space-2)",
                        flexWrap: "wrap",
                      }}
                    >
                      <SchemeLogo amcName={row.amc_name} schemeName={row.name} size="sm" />
                      <Link
                        to={`/explore/funds/${row.scheme_id}`}
                        className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
                        style={{
                          color: "var(--ui-text)",
                          fontWeight: row.held ? "var(--type-h1-weight)" : "var(--type-body-medium-weight)",
                          fontSize: "var(--type-body-size)",
                          textDecoration: "none",
                        }}
                      >
                        {row.name}
                      </Link>
                      <HeldBadge held={row.held} />
                    </div>
                  </td>
                  <td
                    style={{
                      padding: "var(--space-2) var(--space-1)",
                      textAlign: "right",
                      fontFamily: "var(--type-data-font)",
                      fontSize: "var(--type-data-size)",
                      fontWeight: "var(--type-h1-weight)",
                      color: valueColor(raw),
                      whiteSpace: "nowrap",
                    }}
                  >
                    {text}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}

      <p
        data-testid="ex-home-top5-note"
        style={{
          margin: 0,
          fontSize: "var(--type-caption-size)",
          lineHeight: "var(--type-caption-line-height)",
          color: "var(--ui-text-muted)",
        }}
      >
        {footnoteText(measure, formattedDate, category.average_ret_3y)}
      </p>

      {showIndexNote && (
        <p
          style={{
            margin: 0,
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.indexNote}
        </p>
      )}
    </section>
  );
}
