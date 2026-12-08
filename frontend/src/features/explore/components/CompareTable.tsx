import { Fragment } from "react";
import { SchemeLogo } from "@/components/SchemeLogo";
import { formatDate, formatPercent, formatRupees } from "@/lib/format";
import { exploreCompareCopy as copy, exploreCopy } from "../exploreCopy";
import type { CompareFund, PairOverlap } from "../types";
import type { CompareTableProps } from "./CompareTable.props";

function fill(template: string, values: Record<string, string>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => values[key] ?? "");
}

function lakhToCrore(value: string | null | undefined): string | null {
  if (value == null) return null;
  const trimmed = value.trim();
  if (!/^-?\d+(?:\.\d+)?$/.test(trimmed)) return null;
  const isNegative = trimmed.startsWith("-");
  const unsigned = isNegative ? trimmed.slice(1) : trimmed;
  const [whole, fraction = ""] = unsigned.split(".");
  const digits = whole.padStart(3, "0");
  const shifted = `${digits.slice(0, -2)}.${digits.slice(-2)}${fraction}`;
  return isNegative ? `-${shifted}` : shifted;
}

function planLabel(planType: string | null): string | null {
  if (planType === "direct") return exploreCopy.variant.direct;
  if (planType === "regular") return exploreCopy.variant.regular;
  return null;
}

function portfolioReasonText(reason: string | null): string {
  switch (reason) {
    case "no_portfolio":
      return copy.portfolioNeedsStatement;
    case "consent_required":
      return copy.portfolioNeedsConsent;
    case "no_lookthrough":
      return copy.portfolioNotAnalysed;
    case "no_disclosure":
      return copy.portfolioNoDisclosure;
    default:
      return "";
  }
}

function pairReasonText(reason: PairOverlap["reason"]): string {
  switch (reason) {
    case "no_disclosure":
      return copy.reasonNoDisclosure;
    case "no_stock_holdings":
      return copy.reasonNoStockHoldings;
    default:
      return "";
  }
}

function positiveReturnValue(value: string | null): number | null {
  if (value == null) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
}

function managerText(fund: CompareFund): string {
  if (fund.manager_name === null) return copy.managerNotAvailable;
  if (fund.manager_since === null) return fund.manager_name;
  return `${fund.manager_name}, ${fund.manager_since.slice(0, 4)}`;
}

export function CompareTable({ data, categoryNames, onRemove }: CompareTableProps) {
  const fundNameById = Object.fromEntries(data.rows.map((row) => [row.scheme_id, row.name]));

  const positiveReturns = data.rows.map((row) => positiveReturnValue(row.ret_3y));
  const maxPositiveReturn = positiveReturns.reduce<number>(
    (max, value) => (value !== null && value > max ? value : max),
    0
  );

  const planTypes = data.rows
    .map((row) => row.plan_type)
    .filter((plan): plan is string => plan !== null);
  const allSamePlan =
    planTypes.length === data.rows.length &&
    planTypes.length > 0 &&
    new Set(planTypes).size === 1;
  const asOfText = formatDate(data.as_of);
  const footnoteStart = allSamePlan
    ? fill(copy.footnotePlan, {
        plan: planLabel(planTypes[0]) ?? planTypes[0],
        date: asOfText,
      })
    : fill(copy.footnoteDate, { date: asOfText });
  const holdingsDates = [
    ...new Set(
      data.rows
        .map((row) => row.holdings_as_of)
        .filter((date): date is string => date !== null)
    ),
  ]
    .sort()
    .map(formatDate)
    .join(" and ");
  const footnoteText = [
    footnoteStart,
    copy.footnoteDisclaimer,
    ...(holdingsDates ? [fill(copy.footnoteOverlap, { dates: holdingsDates })] : []),
  ].join(" ");

  const cellStyle = {
    padding: "var(--space-2) var(--space-3)",
    textAlign: "center" as const,
    borderBottom: "1px solid var(--ui-divider)",
    fontSize: "var(--type-caption-size)",
    color: "var(--ui-text)",
    verticalAlign: "middle" as const,
  };

  const rowHeaderStyle = {
    padding: "var(--space-2) var(--space-3)",
    textAlign: "left" as const,
    borderBottom: "1px solid var(--ui-divider)",
    fontSize: "var(--type-caption-size)",
    fontWeight: "var(--type-body-medium-weight)",
    color: "var(--ui-text-muted)",
    verticalAlign: "middle" as const,
    whiteSpace: "nowrap" as const,
  };

  return (
    <div
      style={{
        display: "grid",
        gap: "var(--space-2)",
        padding: "var(--space-4)",
        backgroundColor: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-lg)",
        fontFamily: "var(--font-body)",
      }}
    >
      <div style={{ overflowX: "auto" }}>
        <table
          data-testid="ex-compare-table"
          style={{
            width: "100%",
            borderCollapse: "collapse",
            tableLayout: "fixed",
          }}
        >
          <thead>
            <tr>
              <th
                style={{
                  padding: "var(--space-2) var(--space-3)",
                  borderBottom: "1px solid var(--ui-divider)",
                  textAlign: "left",
                }}
              />
              {data.rows.map((fund: CompareFund) => (
                <th
                  key={fund.scheme_id}
                  scope="col"
                  data-testid="ex-compare-col"
                  tabIndex={-1}
                  className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
                  style={{
                    padding: "var(--space-2) var(--space-3)",
                    borderBottom: "1px solid var(--ui-divider)",
                    textAlign: "center",
                    verticalAlign: "top",
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      gap: "var(--space-1)",
                    }}
                  >
                    <SchemeLogo
                      amcName={fund.amc_name}
                      schemeName={fund.name}
                      size="md"
                    />
                    <b
                      style={{
                        fontFamily: "var(--font-display)",
                        fontSize: "var(--type-caption-size)",
                        fontWeight: "var(--type-h1-weight)",
                        color: "var(--ui-text)",
                      }}
                    >
                      {fund.name}
                    </b>
                    <small
                      style={{
                        fontSize: "var(--type-caption-size)",
                        fontWeight: "var(--type-body-medium-weight)",
                        color: "var(--ui-text-muted)",
                      }}
                    >
                      {fund.amc_name}
                    </small>
                    <button
                      type="button"
                      data-testid="ex-compare-remove"
                      aria-label={fill(copy.removeFund, { name: fund.name })}
                      onClick={() => onRemove(fund.scheme_id)}
                      className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)]"
                      style={{
                        border: "none",
                        background: "transparent",
                        padding: "var(--space-1) var(--space-2)",
                        borderRadius: "var(--radius-sm)",
                        fontSize: "var(--type-caption-size)",
                        color: "var(--ui-text-muted)",
                        cursor: "pointer",
                      }}
                    >
                      {copy.remove}
                    </button>
                  </div>
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            <tr data-testid="ex-compare-row-plan">
              <th scope="row" style={rowHeaderStyle}>
                {copy.rowPlanCategory}
              </th>
              {data.rows.map((fund) => {
                const plan = planLabel(fund.plan_type);
                const category = fund.category_key
                  ? categoryNames[fund.category_key]
                  : undefined;
                const text = [plan, category || "—"].filter(Boolean).join(", ");
                return (
                  <td key={fund.scheme_id} style={cellStyle}>
                    {text || "—"}
                  </td>
                );
              })}
            </tr>

            <tr data-testid="ex-compare-row-returns">
              <th scope="row" style={rowHeaderStyle}>
                {copy.rowReturns}
              </th>
              {data.rows.map((fund) => {
                const text = [fund.ret_1y, fund.ret_3y, fund.ret_5y]
                  .map((value, index) => {
                    const formatted = formatPercent(value, { digits: 1 });
                    return index < 2 ? formatted.replace("%", "") : formatted;
                  })
                  .join(" / ");
                return (
                  <td key={fund.scheme_id} style={cellStyle}>
                    {text}
                  </td>
                );
              })}
            </tr>

            <tr data-testid="ex-compare-row-bar">
              <th scope="row" style={rowHeaderStyle}>
                {copy.rowReturn3y}
              </th>
              {data.rows.map((fund, index) => {
                const value = positiveReturns[index];
                const widthPct =
                  value !== null && maxPositiveReturn > 0
                    ? value === maxPositiveReturn
                      ? "100%"
                      : `${((value / maxPositiveReturn) * 100).toFixed(4)}%`
                    : null;
                return (
                  <td key={fund.scheme_id} style={cellStyle}>
                    {widthPct !== null && (
                      <div
                        style={{
                          width: "100%",
                          height: "var(--space-2)",
                          backgroundColor: "var(--ui-divider)",
                          borderRadius: "999px",
                          overflow: "hidden",
                        }}
                      >
                        <div
                          role="img"
                          data-testid="ex-compare-bar"
                          aria-label={`${fund.name}: ${formatPercent(fund.ret_3y, { digits: 1 })}`}
                          style={{
                            width: widthPct,
                            height: "100%",
                            backgroundColor: "var(--c3)",
                            borderRadius: "999px",
                          }}
                        />
                      </div>
                    )}
                  </td>
                );
              })}
            </tr>

            <tr data-testid="ex-compare-row-volatility">
              <th scope="row" style={rowHeaderStyle}>
                {copy.rowVolatility}
              </th>
              {data.rows.map((fund) => (
                <td key={fund.scheme_id} style={cellStyle}>
                  {formatPercent(fund.volatility_3y, { digits: 1 })}
                </td>
              ))}
            </tr>

            <tr data-testid="ex-compare-row-drawdown">
              <th scope="row" style={rowHeaderStyle}>
                {copy.rowDrawdown}
              </th>
              {data.rows.map((fund) => (
                <td key={fund.scheme_id} style={cellStyle}>
                  {formatPercent(fund.max_drawdown_3y, { digits: 1 })}
                </td>
              ))}
            </tr>

            <tr data-testid="ex-compare-row-cost">
              <th scope="row" style={rowHeaderStyle}>
                {copy.rowCost}
              </th>
              {data.rows.map((fund) => (
                <td key={fund.scheme_id} style={cellStyle}>
                  {formatPercent(fund.ter, { digits: 2 })}
                </td>
              ))}
            </tr>

            <tr data-testid="ex-compare-row-size">
              <th scope="row" style={rowHeaderStyle}>
                {copy.rowSize}
              </th>
              {data.rows.map((fund) => {
                const crore = lakhToCrore(fund.aum);
                return (
                  <td key={fund.scheme_id} style={cellStyle}>
                    {crore !== null
                      ? fill(copy.sizeCr, { amount: formatRupees(crore) })
                      : "—"}
                  </td>
                );
              })}
            </tr>

            <tr data-testid="ex-compare-row-top10">
              <th scope="row" style={rowHeaderStyle}>
                {copy.rowTop10}
              </th>
              {data.rows.map((fund) => {
                if (fund.top10_weight !== null) {
                  return (
                    <td key={fund.scheme_id} style={cellStyle}>
                      {formatPercent(fund.top10_weight, { digits: 0 })}
                    </td>
                  );
                }
                return (
                  <td key={fund.scheme_id} style={cellStyle}>
                    {fund.holdings_as_of === null ? (
                      <>
                        <span>—</span>{" "}
                        <small
                          style={{
                            display: "block",
                            fontSize: "var(--type-caption-size)",
                            color: "var(--ui-text-muted)",
                          }}
                        >
                          {copy.portfolioNoDisclosure}
                        </small>
                      </>
                    ) : (
                      "—"
                    )}
                  </td>
                );
              })}
            </tr>

            <tr data-testid="ex-compare-row-manager">
              <th scope="row" style={rowHeaderStyle}>
                {copy.rowManager}
              </th>
              {data.rows.map((fund) => (
                <td key={fund.scheme_id} style={cellStyle}>
                  {managerText(fund)}
                </td>
              ))}
            </tr>

            {data.rows.length >= 2 && (
              <tr
                data-testid="ex-compare-row-pairs"
                style={{ backgroundColor: "var(--pos-bg)" }}
              >
                <th scope="row" style={rowHeaderStyle}>
                  {copy.rowPairs}
                </th>
                <td colSpan={data.rows.length} style={cellStyle}>
                  {data.pair_overlaps.map((pair, index) => {
                    const nameA = fundNameById[pair.a] ?? pair.a;
                    const nameB = fundNameById[pair.b] ?? pair.b;
                    const pairText =
                      pair.status === "ok" && pair.overlap_pct !== null
                        ? fill(copy.pairLine, {
                            a: nameA,
                            b: nameB,
                            pct: formatPercent(pair.overlap_pct, { digits: 0 }).replace("%", ""),
                          })
                        : fill(copy.pairUnavailable, {
                            a: nameA,
                            b: nameB,
                            reason: pairReasonText(pair.reason),
                          });

                    return (
                      <Fragment key={`${pair.a}-${pair.b}`}>
                        {index > 0 && " · "}
                        <span data-testid="ex-compare-pair">{pairText}</span>
                      </Fragment>
                    );
                  })}
                </td>
              </tr>
            )}

            <tr
              data-testid="ex-compare-row-portfolio"
              style={{ backgroundColor: "var(--pos-bg)" }}
            >
              <th scope="row" style={rowHeaderStyle}>
                {copy.rowPortfolio}
              </th>
              {data.rows.map((fund) => {
                const overlap = fund.portfolio_overlap;
                if (overlap.status === "ok" && overlap.overlap_pct !== null) {
                  const pctText = formatPercent(overlap.overlap_pct, { digits: 0 });
                  return (
                    <td key={fund.scheme_id} style={cellStyle}>
                      {overlap.partial
                        ? `${exploreCopy.fitCard.chipAtLeast} ${pctText}`
                        : pctText}
                    </td>
                  );
                }
                const reason = portfolioReasonText(overlap.reason);
                return (
                  <td key={fund.scheme_id} style={cellStyle}>
                    <span>—</span>
                    {reason && (
                      <>
                        {" "}
                        <small
                          style={{
                            display: "block",
                            fontSize: "var(--type-caption-size)",
                            color: "var(--ui-text-muted)",
                          }}
                        >
                          {reason}
                        </small>
                      </>
                    )}
                  </td>
                );
              })}
            </tr>

            <tr data-testid="ex-compare-row-held">
              <th scope="row" style={{ ...rowHeaderStyle, borderBottom: "none" }}>
                {copy.rowHeld}
              </th>
              {data.rows.map((fund) => (
                <td key={fund.scheme_id} style={{ ...cellStyle, borderBottom: "none" }}>
                  {fund.held ? (
                    <span
                      style={{
                        display: "inline-block",
                        padding: "var(--space-1) var(--space-2)",
                        borderRadius: "999px",
                        backgroundColor: "var(--pos-bg)",
                        color: "var(--pos-text)",
                        fontSize: "var(--type-caption-size)",
                        fontWeight: "var(--type-h2-weight)",
                      }}
                    >
                      {copy.yes}
                    </span>
                  ) : (
                    copy.no
                  )}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>

      <p
        data-testid="ex-compare-footnote"
        style={{
          margin: 0,
          marginTop: "var(--space-1)",
          fontSize: "var(--type-caption-size)",
          color: "var(--ui-text-muted)",
        }}
      >
        {footnoteText}
      </p>
    </div>
  );
}
