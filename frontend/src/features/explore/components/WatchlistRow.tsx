import { SchemeLogo } from "@/components/SchemeLogo";
import { AppLink } from "@/shell/nav/AppLink";
import { paths } from "@/shell/nav/paths";
import { formatPercent } from "@/lib/format";
import {
  changeDirection,
  formatNav,
  planPill,
  shortCategory,
} from "../../individual-fund/fundFormat";
import { exploreCompareCopy, exploreWatchlistCopy as copy } from "../exploreCopy";
import { formatDate } from "../exploreFormat";
import { HeldBadge } from "./HeldBadge";
import type { WatchlistRowProps } from "./WatchlistRow.props";

function returnToneColor(value: string | null | undefined): string {
  const dir = changeDirection(value);
  if (dir === "up") return "var(--pos-text)";
  if (dir === "down") return "var(--neg-text)";
  return "var(--ui-text)";
}

export function WatchlistRow({
  row,
  onAlerts,
  onRemove,
  busy = false,
  selected = false,
  compareDisabled = false,
  onToggleCompare,
}: WatchlistRowProps) {
  const isStale = row.data_flags.includes("stale_price");
  const isMissingPrice = row.data_flags.includes("missing_price");
  const categoryText = shortCategory(row.category);
  const planText = planPill(row.plan);
  const subline = [categoryText, planText].filter(Boolean).join(" · ");

  const navDisplay = isMissingPrice ? formatPercent(null) : formatNav(row.nav);
  const ret1yDisplay = isMissingPrice
    ? formatPercent(null)
    : formatPercent(row.return_1y_pct, { digits: 1 });
  const ret3yDisplay = isMissingPrice
    ? formatPercent(null)
    : formatPercent(row.return_3y_pct, { digits: 1 });
  const costDisplay = formatPercent(row.cost, { digits: 2 });

  const cellStyle = {
    padding: "var(--space-2) var(--space-3)",
    borderBottom: "1px solid var(--ui-divider)",
    fontFamily: "var(--type-body-font)",
    fontSize: "var(--type-body-size)",
    lineHeight: "var(--type-body-line-height)",
    color: "var(--ui-text)",
    verticalAlign: "middle",
  } as const;

  const numCellStyle = {
    ...cellStyle,
    textAlign: "right",
    fontVariantNumeric: "tabular-nums",
    whiteSpace: "nowrap",
  } as const;

  return (
    <tr
      data-testid="ex-watch-row"
      className="hover:bg-[var(--ui-row-hover)]"
      style={{ transition: "background var(--motion-fast)" }}
    >
      <td style={cellStyle}>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "var(--space-2)",
          }}
        >
          <input
            type="checkbox"
            data-testid="ex-watch-compare-check"
            checked={selected}
            disabled={compareDisabled && !selected}
            aria-label={`${selected ? exploreCompareCopy.toggleIn : exploreCompareCopy.toggleAdd}: ${row.name}`}
            title={compareDisabled && !selected ? exploreCompareCopy.toggleFull : undefined}
            onChange={() => onToggleCompare?.(row.scheme_id)}
            className="h-4 w-4 shrink-0 rounded border border-[var(--ui-border)] accent-[var(--pos)] focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
          />
          <SchemeLogo
            amcName={row.amc_name}
            schemeName={row.name}
            size="sm"
          />
          <div>
            <div
              style={{
                fontWeight: "var(--type-h2-weight)",
                color: "var(--ui-text)",
              }}
            >
              <AppLink
                to={paths.explore.fund(row.scheme_id)}
                className="text-[var(--ui-text)] focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:underline"
              >
                {row.name}
              </AppLink>
            </div>
            {(subline || row.held) && (
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: "var(--space-2)",
                  fontSize: "var(--type-caption-size)",
                  lineHeight: "var(--type-caption-line-height)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {subline && <span>{subline}</span>}
                <HeldBadge held={row.held} />
              </div>
            )}
          </div>
        </div>
      </td>

      <td style={numCellStyle}>
        <div>{navDisplay}</div>
        {isStale && row.nav_date && (
          <div
            style={{
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.asOf.replace("{date}", formatDate(row.nav_date))}
          </div>
        )}
      </td>

      <td
        style={{
          ...numCellStyle,
          color: isMissingPrice
            ? "var(--ui-text)"
            : returnToneColor(row.return_1y_pct),
        }}
      >
        {ret1yDisplay}
      </td>

      <td
        style={{
          ...numCellStyle,
          color: isMissingPrice
            ? "var(--ui-text)"
            : returnToneColor(row.return_3y_pct),
        }}
      >
        {ret3yDisplay}
      </td>

      <td style={numCellStyle}>{costDisplay}</td>

      {/* The backend is retiring these lines (field stays, empty): an empty list renders nothing. */}
      <td data-testid="ex-watch-changed" style={{ ...cellStyle, color: "var(--ui-text)" }}>
        {row.what_changed?.map((line, index) => <div key={index}>{line}</div>)}
      </td>

      <td style={numCellStyle}>
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "flex-end",
            gap: "var(--space-2)",
          }}
        >
          <button
            type="button"
            role="switch"
            aria-checked={row.alerts}
            aria-label={copy.alertsLabel.replace("{fund}", row.name)}
            data-testid="ex-watch-alerts"
            disabled={busy}
            onClick={() => onAlerts(row.scheme_id, !row.alerts)}
            className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
            style={{
              padding: "var(--space-1) var(--space-2)",
              border: "1px solid var(--ui-border)",
              borderRadius: "var(--radius-sm)",
              background: row.alerts ? "var(--pos-bg)" : "var(--ui-card)",
              color: row.alerts ? "var(--pos-text)" : "var(--ui-text-muted)",
              fontFamily: "var(--type-body-font)",
              fontSize: "var(--type-caption-size)",
              fontWeight: "var(--type-body-medium-weight)",
              lineHeight: "var(--type-caption-line-height)",
              cursor: busy ? "not-allowed" : "pointer",
              transition: "background var(--motion-fast), color var(--motion-fast)",
            }}
          >
            {row.alerts ? copy.on : copy.off}
          </button>

          <button
            type="button"
            aria-label={copy.removeLabel.replace("{fund}", row.name)}
            data-testid="ex-watch-remove"
            disabled={busy}
            onClick={() => onRemove(row.scheme_id)}
            className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)]"
            style={{
              padding: "var(--space-1) var(--space-2)",
              border: "1px solid var(--ui-border)",
              borderRadius: "var(--radius-sm)",
              background: "transparent",
              color: "var(--ui-text-muted)",
              fontFamily: "var(--type-body-font)",
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              cursor: busy ? "not-allowed" : "pointer",
              transition: "background var(--motion-fast), color var(--motion-fast)",
            }}
          >
            {copy.remove}
          </button>
        </div>
      </td>
    </tr>
  );
}
