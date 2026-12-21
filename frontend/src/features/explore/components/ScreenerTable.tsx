import { Link } from "react-router";
import { SchemeLogo } from "@/components/SchemeLogo";
import { formatPercent } from "@/lib/format";
import { paths } from "@/shell/nav/paths";
import { exploreScreenerPageCopy as copy } from "../exploreCopy";
import { formatCrore } from "../exploreFormat";
import type { ScreenerResult } from "../types";
import { HeldBadge } from "./HeldBadge";
import { ScoreChip } from "./ScoreChip";
import { ShortHistoryNote } from "./ShortHistoryNote";
import type { ScreenerTableProps } from "./ScreenerTable.props";
import { SortableTable, type SortableColumn } from "./SortableTable";

type ScreenerRow = ScreenerResult["rows"][number];

function lakhToCrore(value: string | null | undefined): string | null {
  if (value === null || value === undefined) return null;
  const trimmed = value.trim();
  if (!trimmed) return null;
  const [whole, fraction = ""] = trimmed.split(".");
  if (!/^\d+$/.test(whole) || (fraction !== "" && !/^\d+$/.test(fraction))) {
    return null;
  }
  const digits = whole.padStart(3, "0");
  return `${digits.slice(0, -2)}.${digits.slice(-2)}${fraction}`;
}

export function ScreenerTable({
  rows,
  sort,
  onSort,
  showRisk: _showRisk,
  showScore,
}: ScreenerTableProps) {
  const columns: SortableColumn<ScreenerRow>[] = [
    {
      key: "name",
      label: copy.colFund,
      sortable: true,
      firstDir: "asc",
      align: "start",
      render: (row) => (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-2)",
            minWidth: 0,
          }}
        >
          <SchemeLogo amcName={row.amc_name} schemeName={row.name} size="sm" />
          <div style={{ minWidth: 0 }}>
            <Link
              data-testid="ex-screen-row-link"
              to={paths.explore.fund(row.scheme_id)}
              className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:underline"
              style={{
                color: "var(--ui-text)",
                fontWeight: "var(--type-body-medium-weight)",
                textDecoration: "none",
                borderRadius: "var(--radius-sm)",
              }}
            >
              {row.name}
            </Link>
            <div
              style={{
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
                color: "var(--ui-text-muted)",
              }}
            >
              {row.amc_name}
            </div>
            <ShortHistoryNote status={row.history_status} variant="row" testId="ex-screen-short-history" />
          </div>
          <HeldBadge held={row.held} />
        </div>
      ),
    },
    {
      key: "ret_1y",
      label: copy.col1y,
      sortable: true,
      firstDir: "desc",
      align: "end",
      render: (row) => formatPercent(row.ret_1y, { digits: 1 }),
    },
    {
      key: "ret_3y",
      label: copy.col3y,
      sortable: true,
      firstDir: "desc",
      align: "end",
      render: (row) => formatPercent(row.ret_3y, { digits: 1 }),
    },
    {
      key: "ret_5y",
      label: copy.col5y,
      sortable: true,
      firstDir: "desc",
      align: "end",
      render: (row) => formatPercent(row.ret_5y, { digits: 1 }),
    },
    {
      key: "cost",
      label: copy.colCost,
      sortable: true,
      firstDir: "asc",
      align: "end",
      render: (row) => formatPercent(row.ter, { digits: 2 }),
    },
    {
      key: "size",
      label: copy.colSize,
      sortable: true,
      firstDir: "desc",
      align: "end",
      render: (row) => formatCrore(lakhToCrore(row.aum)),
    },
  ];

  if (showScore) {
    columns.push({
      key: "score",
      label: copy.colScore,
      sortable: false,
      testId: "ex-screen-col-score",
      render: (row) => (
        <div style={{ display: "flex", justifyContent: "center" }}>
          <ScoreChip score={row.score} visible={showScore} />
        </div>
      ),
    });
  }

  return (
    <div data-testid="ex-screen-table" style={{ overflowX: "auto" }}>
      <SortableTable
        columns={columns}
        rows={rows}
        sort={sort}
        onSort={onSort}
        rowKey={(row) => row.scheme_id}
        ariaLabel={copy.resultsLabel}
        rowTestId="ex-screen-row"
      />
    </div>
  );
}
