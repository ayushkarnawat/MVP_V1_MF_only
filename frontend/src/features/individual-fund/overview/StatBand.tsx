import { useState } from "react";
import { ChevronRight } from "lucide-react";
import { Badge } from "@/components/Badge";
import { Skeleton } from "@/components/ui/skeleton";
import { APPROXIMATE_COPY } from "@/lib/approximateCopy";
import { CLICK_ROW } from "@/lib/clickable";
import { formatDecimal } from "@/lib/decimal";
import { formatPercent, formatRupees } from "@/lib/format";
import { useScope } from "@/shell/scope/ScopeContext";
import type { CompositionResponse, FundPageMode, SummaryResponse, ScoreResponse } from "../types";
import type { FundSection } from "../useFundSection";
import { DEBT_DETAIL_LABELS, DEBT_STAT_LABELS, FUND_FRAME_COPY, heldByLine, notHeldLine, TILE_TITLES, type TileId } from "../fundCopy";
import {
  changeDirection,
  formatSignedPercent,
  formatSignedRupees,
  formatXirr,
  planPill,
  shareLine,
} from "../fundFormat";
import { FundScoreSection } from "./FundScoreSection";
import { TileDialog } from "./TileDialog";

export interface StatBandProps {
  summary: SummaryResponse;
  mode?: FundPageMode;
  score: FundSection<ScoreResponse>;
  refreshing?: boolean;
  composition?: CompositionResponse | null;
}

export function StatBand({ summary, refreshing, composition, mode = "portfolio" }: StatBandProps) {
  const { viewMode, selectedMember, setAggregate } = useScope();
  const [tile, setTile] = useState<TileId | null>(null);

  const { tiles } = summary;

  const renderFigures = () => {
    if (refreshing) {
      return (
        <div
          role="status"
          aria-label="Loading figures"
          className="grid grid-cols-2 gap-4 md:grid-cols-5 p-2"
        >
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
      );
    }

    if (!summary.held) {
      return (
        <div role="status" data-testid="not-held" className="p-4 space-y-2">
          <p className="text-sm font-medium text-[var(--ui-text)]">
            {notHeldLine(viewMode === "member" ? selectedMember?.name ?? "this member" : undefined)}
          </p>
          {viewMode === "member" && summary.held_by_other_members &&
            summary.held_by_other_members.length > 0 && (
              <p className="text-xs text-[var(--ui-text-muted)]">
                {heldByLine(summary.held_by_other_members.map((m) => m.name))}
              </p>
            )}
          {viewMode === "member" && <button
            type="button"
            onClick={setAggregate}
            className="text-xs font-semibold text-[var(--c2)] hover:underline"
          >
            {FUND_FRAME_COPY.familyCombined}
          </button>}
        </div>
      );
    }

    const gainDir = changeDirection(tiles.total_gain);
    const gainDirColor =
      gainDir === "up"
        ? "text-[var(--pos-text)]"
        : gainDir === "down"
          ? "text-[var(--neg-text)]"
          : "text-[var(--ui-text)]";

    const valueSub = shareLine(tiles.share_of_portfolio_pct);
    const gainSub =
      tiles.total_gain_pct != null
        ? formatSignedPercent(tiles.total_gain_pct, 1)
        : "";
    const terFigure = tiles.expense_ratio?.value
      ? formatPercent(tiles.expense_ratio.value, { digits: 2 })
      : "—";
    const terSub = tiles.expense_ratio
      ? planPill(tiles.expense_ratio.plan)
      : "";

    const handleTileKeyDown = (e: React.KeyboardEvent, id: TileId) => {
      if (e.key === "Enter") {
        setTile(id);
      } else if (e.key === " ") {
        e.preventDefault();
        setTile(id);
      }
    };

    const debtProfile =
      composition?.kind === "debt"
        ? composition.debt_profile
        : null;
    const debtYtm = debtProfile?.ytm ?? null;
    const debtModDuration = debtProfile?.modified_duration ?? null;
    const extraCols = (debtYtm !== null ? 1 : 0) + (debtModDuration !== null ? 1 : 0);
    const mdColsClass =
      extraCols === 2
        ? "md:grid-cols-7"
        : extraCols === 1
          ? "md:grid-cols-6"
          : "md:grid-cols-5";

    return (
      <div
        role="group"
        aria-label="Key figures"
        className={`grid grid-cols-2 divide-y divide-[var(--ui-divider)] ${mdColsClass} md:divide-y-0 md:divide-x md:divide-[var(--ui-divider)]`}
      >
        {/* 1. Value */}
        <div
          role="button"
          tabIndex={0}
          aria-haspopup="dialog"
          data-testid="tile-value"
          className={`p-3 group ${CLICK_ROW}`}
          onClick={() => setTile("value")}
          onKeyDown={(e) => handleTileKeyDown(e, "value")}
        >
          <div className="flex items-center justify-between text-xs text-[var(--ui-text-muted)]">
            <span>{TILE_TITLES.value}</span>
            <ChevronRight
              className="h-3.5 w-3.5 opacity-0 group-hover:opacity-100 group-focus:opacity-100 transition-opacity shrink-0"
              aria-hidden="true"
            />
          </div>
          <span
            data-testid="tile-value-figure"
            className="block text-[19px] font-bold font-display tabular-nums mt-1 text-[var(--ui-text)]"
          >
            {formatRupees(tiles.current_value)}
          </span>
          {valueSub ? (
            <span
              data-testid="tile-value-sub"
              className="block text-xs mt-0.5 text-[var(--ui-text-muted)]"
            >
              {valueSub}
            </span>
          ) : null}
        </div>

        {/* 2. Invested */}
        <div
          role="button"
          tabIndex={0}
          aria-haspopup="dialog"
          data-testid="tile-invested"
          className={`p-3 group ${CLICK_ROW}`}
          onClick={() => setTile("invested")}
          onKeyDown={(e) => handleTileKeyDown(e, "invested")}
        >
          <div className="flex items-center justify-between text-xs text-[var(--ui-text-muted)]">
            <span>{TILE_TITLES.invested}</span>
            <ChevronRight
              className="h-3.5 w-3.5 opacity-0 group-hover:opacity-100 group-focus:opacity-100 transition-opacity shrink-0"
              aria-hidden="true"
            />
          </div>
          <span
            data-testid="tile-invested-figure"
            className="block text-[19px] font-bold font-display tabular-nums mt-1 text-[var(--ui-text)]"
          >
            {formatRupees(tiles.invested)}
          </span>
          {summary.details.opening_lot ? (
            summary.details.opening_lot.cost_source === "nav_on_start" ? (
              <span data-testid="approx-badge" className="block mt-0.5">
                <Badge variant="warning">{APPROXIMATE_COPY.badge}</Badge>
              </span>
            ) : (
              <span
                data-testid="approx-note"
                className="block text-xs mt-0.5 text-[var(--ui-text-muted)]"
              >
                {APPROXIMATE_COPY.note}
              </span>
            )
          ) : null}
        </div>

        {/* 3. Gain */}
        <div
          role="button"
          tabIndex={0}
          aria-haspopup="dialog"
          data-testid="tile-gain"
          className={`p-3 group ${CLICK_ROW}`}
          onClick={() => setTile("gain")}
          onKeyDown={(e) => handleTileKeyDown(e, "gain")}
        >
          <div className="flex items-center justify-between text-xs text-[var(--ui-text-muted)]">
            <span>{TILE_TITLES.gain}</span>
            <ChevronRight
              className="h-3.5 w-3.5 opacity-0 group-hover:opacity-100 group-focus:opacity-100 transition-opacity shrink-0"
              aria-hidden="true"
            />
          </div>
          <span
            data-testid="tile-gain-figure"
            data-direction={gainDir}
            className={`block text-[19px] font-bold font-display tabular-nums mt-1 ${gainDirColor}`}
          >
            {formatSignedRupees(tiles.total_gain)}
          </span>
          {gainSub ? (
            <span
              data-testid="tile-gain-sub"
              className={`block text-xs mt-0.5 ${gainDirColor}`}
            >
              {gainSub}
            </span>
          ) : null}
        </div>

        {/* 4. XIRR */}
        <div
          role="button"
          tabIndex={0}
          aria-haspopup="dialog"
          data-testid="tile-xirr"
          className={`p-3 group ${CLICK_ROW}`}
          onClick={() => setTile("xirr")}
          onKeyDown={(e) => handleTileKeyDown(e, "xirr")}
        >
          <div className="flex items-center justify-between text-xs text-[var(--ui-text-muted)]">
            <span>{TILE_TITLES.xirr}</span>
            <ChevronRight
              className="h-3.5 w-3.5 opacity-0 group-hover:opacity-100 group-focus:opacity-100 transition-opacity shrink-0"
              aria-hidden="true"
            />
          </div>
          <span
            data-testid="tile-xirr-figure"
            className="block text-[19px] font-bold font-display tabular-nums mt-1 text-[var(--ui-text)]"
          >
            {formatXirr(tiles.xirr)}
          </span>
        </div>

        {/* 5. TER */}
        <div
          role="button"
          tabIndex={0}
          aria-haspopup="dialog"
          data-testid="tile-ter"
          className={`p-3 group ${CLICK_ROW}`}
          onClick={() => setTile("ter")}
          onKeyDown={(e) => handleTileKeyDown(e, "ter")}
        >
          <div className="flex items-center justify-between text-xs text-[var(--ui-text-muted)]">
            <span>{TILE_TITLES.ter}</span>
            <ChevronRight
              className="h-3.5 w-3.5 opacity-0 group-hover:opacity-100 group-focus:opacity-100 transition-opacity shrink-0"
              aria-hidden="true"
            />
          </div>
          <span
            data-testid="tile-ter-figure"
            className="block text-[19px] font-bold font-display tabular-nums mt-1 text-[var(--ui-text)]"
          >
            {terFigure}
          </span>
          {terSub ? (
            <span
              data-testid="tile-ter-sub"
              className="block text-xs mt-0.5 text-[var(--ui-text-muted)]"
            >
              {terSub}
            </span>
          ) : null}
        </div>

        {/* 6. YTM (debt only) */}
        {debtYtm !== null ? (
          <div className="p-3">
            <div className="text-xs text-[var(--ui-text-muted)]">
              {DEBT_STAT_LABELS.ytm}
            </div>
            <span className="block text-[19px] font-bold font-display tabular-nums mt-1 text-[var(--info-text)]">
              {formatPercent(debtYtm, { digits: 2 })}
            </span>
          </div>
        ) : null}

        {/* 7. Mod. duration (debt only) */}
        {debtModDuration !== null ? (
          <div className="p-3">
            <div className="text-xs text-[var(--ui-text-muted)]">
              {DEBT_STAT_LABELS.modified_duration}
            </div>
            <span className="block text-[19px] font-bold font-display tabular-nums mt-1 text-[var(--info-text)]">
              {`${formatDecimal(debtModDuration)} ${DEBT_DETAIL_LABELS.years}`}
            </span>
          </div>
        ) : null}
      </div>
    );
  };

  return (
    <section
      aria-label="Fund summary"
      className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,22rem)]"
    >
      <div className="rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-4">
        {renderFigures()}
      </div>
      {mode === "portfolio" && <FundScoreSection schemeId={summary.scheme.id} />}
      <TileDialog
        tile={tile}
        summary={summary}
        onClose={() => setTile(null)}
      />
    </section>
  );
}
