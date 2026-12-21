import { useEffect, useState } from "react";
import { Link } from "react-router";
import { SchemeLogo } from "@/components/SchemeLogo";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatPercent } from "@/lib/format";
import { paths } from "@/shell/nav/paths";
import { getSimilarFunds } from "../api";
import { exploreCopy, exploreSimilarCopy as copy } from "../exploreCopy";
import { similarFundsSchema, type SimilarFundsResult } from "../types";
import { HeldBadge } from "./HeldBadge";
import { ShortHistoryNote } from "./ShortHistoryNote";
import type { SimilarFundsProps } from "./SimilarFunds.props";

type LoadState =
  | { status: "loading" }
  | { status: "error" }
  | { status: "ready"; data: SimilarFundsResult };

const cardStyle = {
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
  display: "grid",
  gap: "var(--space-3)",
  fontFamily: "var(--font-body)",
} as const;

const headCellStyle = (align: "start" | "end") => ({
  textAlign: align,
  padding: "var(--space-3)",
  background: "var(--ui-card)",
  fontWeight: "var(--type-body-medium-weight)",
});

const bodyCellStyle = (align: "start" | "end") => ({
  textAlign: align,
  padding: "var(--space-3)",
});

export function SimilarFunds({ schemeId }: SimilarFundsProps) {
  const [state, setState] = useState<LoadState>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: "loading" });

    getSimilarFunds(schemeId, controller.signal)
      .then((data) => {
        if (controller.signal.aborted) return;
        if (similarFundsSchema.check(data, "similar").length > 0) {
          setState({ status: "error" });
          return;
        }
        setState({ status: "ready", data });
      })
      .catch(() => {
        if (controller.signal.aborted) return;
        setState({ status: "error" });
      });

    return () => controller.abort();
  }, [schemeId, attempt]);

  if (state.status === "loading") {
    return (
      <div data-testid="ex-similar-block" style={cardStyle}>
        <div data-testid="ex-similar-loading">
          <SectionState status="loading" label={copy.title}>
            {null}
          </SectionState>
        </div>
      </div>
    );
  }

  if (state.status === "error") {
    return (
      <div data-testid="ex-similar-block" style={cardStyle}>
        <div data-testid="ex-similar-error" role="alert">
          <SectionState
            status="error"
            label={copy.title}
            onRetry={() => setAttempt((count) => count + 1)}
          >
            {null}
          </SectionState>
        </div>
      </div>
    );
  }

  const visibleRows = state.data.rows.slice(0, 5);
  if (visibleRows.length === 0) {
    return null;
  }

  return (
    <div data-testid="ex-similar-block" style={cardStyle}>
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "baseline",
          justifyContent: "space-between",
          gap: "var(--space-2)",
        }}
      >
        <h3
          data-testid="ex-similar-title"
          style={{
            margin: 0,
            fontFamily: "var(--type-h2-font)",
            fontSize: "var(--type-body-size)",
            fontWeight: "var(--type-h2-weight)",
            color: "var(--ui-text)",
          }}
        >
          {copy.title}
        </h3>
        <span
          data-testid="ex-similar-sub"
          style={{
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.subline}
        </span>
      </div>

      <div style={{ overflowX: "auto" }}>
        <table
          data-testid="ex-similar-table"
          aria-label={copy.title}
          style={{
            width: "100%",
            borderCollapse: "collapse",
            color: "var(--ui-text)",
            fontFamily: "var(--font-body)",
            fontSize: "var(--type-body-size)",
            fontVariantNumeric: "tabular-nums",
          }}
        >
          <thead>
            <tr>
              <th scope="col" style={headCellStyle("start")}>{copy.colFund}</th>
              <th scope="col" style={headCellStyle("end")}>{copy.col1y}</th>
              <th scope="col" style={headCellStyle("end")}>{copy.col3y}</th>
              <th scope="col" style={headCellStyle("end")}>{copy.colCost}</th>
            </tr>
          </thead>
          <tbody>
            {visibleRows.map((row) => (
              <tr
                key={row.scheme_id}
                data-testid="ex-similar-row"
                className="hover:bg-[var(--ui-row-hover)]"
              >
                <td style={bodyCellStyle("start")}>
                  <div style={{ display: "flex", alignItems: "center", gap: "var(--space-3)", minWidth: 0 }}>
                    <SchemeLogo amcName={row.amc_name} schemeName={row.name} size="sm" />
                    <div style={{ display: "grid", gap: "var(--space-1)", minWidth: 0 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)", flexWrap: "wrap" }}>
                        <Link
                          to={paths.explore.fund(row.scheme_id)}
                          data-testid="ex-similar-row-link"
                          className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
                          style={{
                            color: "var(--ui-text)",
                            fontWeight: "var(--type-body-medium-weight)",
                            textDecoration: "none",
                            borderRadius: "var(--radius-sm)",
                          }}
                        >
                          {row.name}
                        </Link>
                        <HeldBadge held={row.held} />
                      </div>
                      <small style={{ fontSize: "var(--type-caption-size)", color: "var(--ui-text-muted)" }}>
                        {row.amc_name}
                      </small>
                      <ShortHistoryNote status={row.history_status} variant="row" testId="ex-similar-short-history" />
                    </div>
                  </div>
                </td>
                <td style={bodyCellStyle("end")}>{formatPercent(row.ret_1y, { digits: 1 })}</td>
                <td style={bodyCellStyle("end")}>{formatPercent(row.ret_3y, { digits: 1 })}</td>
                <td style={bodyCellStyle("end")}>{formatPercent(row.ter, { digits: 2 })}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p
        data-testid="ex-similar-note"
        style={{
          margin: 0,
          fontSize: "var(--type-caption-size)",
          color: "var(--ui-text-muted)",
        }}
      >
        {exploreCopy.disclosureCaveat}
      </p>
    </div>
  );
}
