import type { CSSProperties } from "react";
import { formatDate } from "@/lib/format";
import { exploreRiskCopy as copy } from "../exploreCopy";
import { formatRatio } from "../exploreFormat";
import { TermTip } from "./TermTip";
import type { ValuationCardProps } from "./ValuationCard.props";

const captionMutedStyle: CSSProperties = {
  margin: 0,
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  color: "var(--ui-text-muted)",
};

const thRightStyle: CSSProperties = {
  textAlign: "right",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text-muted)",
  paddingBottom: "var(--space-2)",
  paddingLeft: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
};

const thRowStyle: CSSProperties = {
  textAlign: "left",
  fontWeight: "var(--type-body-weight)",
  color: "var(--ui-text)",
  paddingTop: "var(--space-2)",
  paddingBottom: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
};

const tdRightStyle: CSSProperties = {
  textAlign: "right",
  color: "var(--ui-text)",
  fontVariantNumeric: "tabular-nums",
  paddingTop: "var(--space-2)",
  paddingBottom: "var(--space-2)",
  paddingLeft: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
};

export function ValuationCard({ valuation }: ValuationCardProps) {
  const rows = (["pe", "pb"] as const).map((key) => ({
    key,
    label: copy.valuationRows[key],
    fund: formatRatio(valuation.fund[key].value, 1),
    category: formatRatio(valuation.category[key], 1),
    benchmark: key === "pe" ? formatRatio(valuation.benchmark.pe, 1) : "—",
  }));

  return (
    <section
      data-testid="ex-risk-valuation"
      style={{
        background: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        display: "grid",
        gap: "var(--space-3)",
        alignContent: "start",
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
            fontSize: "var(--type-body-size)",
            fontWeight: "var(--type-h2-weight)",
            color: "var(--ui-text)",
          }}
        >
          {copy.valuationTitle}
        </h2>
        {valuation.as_of != null && (
          <span style={captionMutedStyle}>
            {copy.valuationSub.replace("{date}", formatDate(valuation.as_of))}
          </span>
        )}
      </div>

      <div style={{ overflowX: "auto" }}>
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
              <td
                style={{
                  paddingBottom: "var(--space-2)",
                  borderBottom: "1px solid var(--ui-divider)",
                }}
              />
              <th scope="col" style={thRightStyle}>
                {copy.valuationColumns.fund}
              </th>
              <th scope="col" style={thRightStyle}>
                {copy.valuationColumns.category}
              </th>
              <th scope="col" style={thRightStyle}>
                {copy.valuationColumns.benchmark}
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr
                key={row.key}
                data-testid="ex-risk-valuation-row"
                data-key={row.key}
              >
                <th scope="row" style={thRowStyle}>
                  <span
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: "var(--space-1)",
                    }}
                  >
                    <span>{row.label}</span>
                    <TermTip term={row.key} label={row.label} />
                  </span>
                </th>
                <td style={tdRightStyle}>{row.fund}</td>
                <td style={tdRightStyle}>{row.category}</td>
                <td style={tdRightStyle}>{row.benchmark}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p data-testid="ex-risk-valuation-note" style={captionMutedStyle}>
        {copy.categoryFunds.replace("{n}", String(valuation.category.funds))}
      </p>

      {valuation.fund.pe.value === null && (
        <p style={captionMutedStyle}>{copy.fundPeMissing}</p>
      )}

      {valuation.benchmark.reason === "no_index_pe" && (
        <p style={captionMutedStyle}>{copy.noIndexPe}</p>
      )}
    </section>
  );
}
