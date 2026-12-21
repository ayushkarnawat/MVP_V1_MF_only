import { useState, type CSSProperties } from "react";
import { Link } from "react-router";
import { SchemeLogo } from "@/components/SchemeLogo";
import { shortCategory } from "@/features/individual-fund/fundFormat";
import { formatPercent } from "@/lib/format";
import { paths } from "@/shell/nav/paths";
import { exploreCopy as copy } from "../exploreCopy";
import type { ListFundRow } from "../types";
import { CompareToggle } from "./CompareToggle";
import { HeldBadge } from "./HeldBadge";
import { RankCell } from "./RankCell";
import { RowLimitedData, limitedDataMessages } from "./RowLimitedData";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import type { ListSortKey, RankedFundTableProps } from "./RankedFundTable.props";
import { ScoreChip } from "./ScoreChip";
import { ShortHistoryNote } from "./ShortHistoryNote";
import { SortableTable, type SortableColumn } from "./SortableTable";
import { HeldVariantTag, VariantRows, VariantToggle } from "./VariantRows";
import { WatchStar } from "./WatchStar";

function formatIndianInteger(value: bigint): string {
  const s = value.toString();
  if (s.length <= 3) return s;
  const last3 = s.slice(-3);
  const rest = s.slice(0, -3);
  return `${rest.replace(/\B(?=(\d{2})+(?!\d))/g, ",")},${last3}`;
}

function formatSizeCr(aumLakhs: string | null): string {
  if (aumLakhs === null) return "—";
  const match = aumLakhs.trim().match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return "—";
  const isNeg = match[1] === "-";
  const paddedInt = match[2].padStart(3, "0");
  const wholeCrStr = paddedInt.slice(0, -2);
  const firstFracDigit = paddedInt.slice(-2, -1);
  let wholeCr = BigInt(wholeCrStr);
  if (firstFracDigit >= "5") {
    wholeCr += 1n;
  }
  const grouped = formatIndianInteger(wholeCr);
  return isNeg && wholeCr > 0n ? `-${grouped}` : grouped;
}

const cautionChipStyle: CSSProperties = {
  display: "inline-flex",
  alignItems: "center",
  background: "var(--warn-bg)",
  color: "var(--warn-text)",
  borderRadius: "999px",
  padding: "var(--space-1) var(--space-2)",
  fontSize: "var(--type-caption-size)",
  fontWeight: "var(--type-body-medium-weight)",
};

// The read-only contract (RankedFundTable.props.ts) has no table name or loading flag, so they are added here as optional props:
// `ariaLabel` names the table for screen readers; `loading` keeps the header (and its sort buttons) mounted while the rows reload.
type Props = RankedFundTableProps & { ariaLabel?: string; loading?: boolean };

export function RankedFundTable({
  rows,
  total,
  sort,
  onSort,
  rankVisible,
  scoreVisible,
  showRank = true,
  secondLine = "amc",
  categoryNames,
  idPrefix,
  ariaLabel,
  loading = false,
}: Props) {
  const displayRank = rankVisible && showRank;
  const columns: SortableColumn<ListFundRow>[] = [];
  const [expanded, setExpanded] = useState<ReadonlySet<string>>(() => new Set());
  const toggleVariants = (schemeId: string) =>
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(schemeId)) next.delete(schemeId);
      else next.add(schemeId);
      return next;
    });
  const variantsId = (schemeId: string) => `${idPrefix}-variants-${schemeId}`;

  if (displayRank) {
    columns.push({
      key: "rank",
      label: copy.category.colRank.replace("{total}", String(total)),
      sortable: true,
      firstDir: "asc",
      testId: `${idPrefix}-col-rank`,
      render: (row) => <RankCell rank={row.rank} visible />,
    });
  }

  columns.push({
    key: "name",
    label: copy.category.colFund,
    sortable: true,
    firstDir: "asc",
    align: "start",
    render: (row) => {
      const subline =
        secondLine === "category"
          ? row.category_key
            ? (categoryNames?.[row.category_key] ?? shortCategory(row.category_key))
            : ""
          : row.amc_name;
      // X2-22: the chip is X2-21's RowLimitedData, which maps the backend's own codes; a code with no
      // sentence draws nothing (owner 8 Dec), but any flag still rules out the young-fund chip.
      const hasLimitedSentence = limitedDataMessages(row.data_flags).length > 0;
      const hasFlags = row.data_flags.length > 0;
      const isYoung = !hasFlags && row.ret_3y === null && row.ret_1y !== null;

      return (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-2)",
            minWidth: 0,
          }}
        >
          <SchemeLogo amcName={row.amc_name} schemeName={row.name} size="sm" />
          <div style={{ display: "grid", gap: "var(--space-1)", minWidth: 0 }}>
            <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)", flexWrap: "wrap" }}>
              <Link
                to={paths.explore.fund(row.scheme_id)}
                data-testid={`${idPrefix}-row-link`}
                className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:underline"
                style={{
                  color: "var(--ui-text)",
                  fontWeight: "var(--type-h2-weight)",
                  textDecoration: "none",
                  borderRadius: "var(--radius-sm)",
                }}
              >
                {row.name}
              </Link>
              <HeldBadge held={row.held} />
              {row.variants && row.variants.length > 0 && (
                <VariantToggle
                  count={row.variants.length + 1}
                  expanded={expanded.has(row.scheme_id)}
                  onToggle={() => toggleVariants(row.scheme_id)}
                  controlsId={variantsId(row.scheme_id)}
                  fundName={row.name}
                />
              )}
              {(() => {
                // Packet X2-20 section 6: the tag names another plan the family holds; when the listed
                // fund itself is held, the HeldBadge covers it and no tag is drawn.
                if (row.held) return null;
                const heldOther = row.variants?.find(
                  (v) => v.held && v.plan !== null && v.plan !== row.plan_type,
                );
                return heldOther?.plan ? <HeldVariantTag plan={heldOther.plan} /> : null;
              })()}
              {hasLimitedSentence && (
                <span data-testid={`${idPrefix}-chip-limited`}>
                  <RowLimitedData flags={row.data_flags} />
                </span>
              )}
              {isYoung && (
                <span data-testid={`${idPrefix}-chip-young`} style={cautionChipStyle}>
                  {copy.states.underThreeYears}
                </span>
              )}
              {/* X3-12: list rows put a fund into the compare tray. */}
              <CompareToggle schemeId={row.scheme_id} fundName={row.name} />
              {/* X2-22: the star in its icon form, as the watchlist packet gives for table rows. */}
              <WatchStar schemeId={row.scheme_id} fundName={row.name} variant="icon" />
            </div>
            {subline && (
              <small
                style={{
                  fontSize: "var(--type-caption-size)",
                  lineHeight: "var(--type-caption-line-height)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {subline}
              </small>
            )}
            <ShortHistoryNote status={row.history_status} variant="row" testId={`${idPrefix}-short-history`} />
          </div>
        </div>
      );
    },
  });

  columns.push(
    {
      key: "ret_1y",
      label: copy.category.col1y,
      sortable: true,
      firstDir: "desc",
      align: "end",
      render: (row) => formatPercent(row.ret_1y),
    },
    {
      key: "ret_3y",
      label: copy.category.col3y,
      sortable: true,
      firstDir: "desc",
      align: "end",
      render: (row) => formatPercent(row.ret_3y),
    },
    {
      key: "ret_5y",
      label: copy.category.col5y,
      sortable: true,
      firstDir: "desc",
      align: "end",
      render: (row) => formatPercent(row.ret_5y),
    },
    {
      key: "cost",
      label: copy.category.colCost,
      sortable: true,
      firstDir: "asc",
      align: "end",
      render: (row) => formatPercent(row.ter, { digits: 2 }),
    },
    {
      key: "size",
      label: copy.category.colSize,
      sortable: true,
      firstDir: "desc",
      align: "end",
      render: (row) => formatSizeCr(row.aum),
    }
  );

  if (scoreVisible) {
    columns.push({
      key: "score",
      label: copy.category.colScore,
      sortable: true,
      firstDir: "desc",
      testId: `${idPrefix}-col-score`,
      render: (row) => <ScoreChip score={row.score} visible />,
    });
  }

  return (
    <SortableTable
      columns={columns}
      rows={loading ? [] : rows}
      empty={
        loading ? (
          <div data-testid={`${idPrefix}-loading`}>
            <SectionState status="loading" label={copy.category.colFund}>
              {null}
            </SectionState>
          </div>
        ) : undefined
      }
      ariaLabel={ariaLabel}
      sort={sort}
      onSort={(next) => onSort(next.key as ListSortKey)}
      rowKey={(row) => row.scheme_id}
      rowTestId={`${idPrefix}-row`}
      afterRow={(row) =>
        row.variants && row.variants.length > 0 && expanded.has(row.scheme_id) ? (
          <VariantRows
            id={variantsId(row.scheme_id)}
            variants={row.variants}
            // VariantRows names the fund cell `fund`; every other key passes through (unknown ones get an empty cell).
            columns={columns.map((c) => (c.key === "name" ? "fund" : c.key))}
            showRank={displayRank}
          />
        ) : null
      }
    />
  );
}
