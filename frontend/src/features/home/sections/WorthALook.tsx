import { ArrowRight } from "lucide-react";
import { Link } from "react-router";
import { Skeleton } from "@/components/ui/skeleton";
import { ScoreChip } from "@/features/explore/components/ScoreChip";
import { AppLink } from "@/shell/nav/AppLink";
import { paths } from "@/shell/nav/paths";
import { formatDataDate } from "../../../lib/dataDates";
import { formatPercent, formatSignedPercent } from "../homeFormat";
import type { WorthCardOut, WorthResponse } from "../types";
import {
  comparisonBars,
  concentrationTrend,
  costScale,
  scoreChip,
  worthChip,
  worthDetail,
  worthHeadline,
} from "../worthCopy";

export interface WorthALookProps {
  status: "loading" | "error" | "data";
  data: WorthResponse | null;
}

function str(value: unknown): string | null {
  if (typeof value === "string") {
    const trimmed = value.trim();
    return trimmed.length > 0 ? trimmed : null;
  }
  if (typeof value === "number" && isFinite(value)) {
    return String(value);
  }
  return null;
}

interface StockItem {
  name: string;
  exposure: string;
}

function parseStocks(raw: unknown): StockItem[] {
  if (!Array.isArray(raw)) return [];
  const result: StockItem[] = [];
  for (const item of raw) {
    if (item && typeof item === "object") {
      const name = str((item as Record<string, unknown>).name);
      const exposure = str((item as Record<string, unknown>).exposure_pct);
      if (name != null && exposure != null) {
        result.push({ name, exposure });
      }
    }
  }
  return result;
}

function UnderperformingVisual({
  evidence,
}: {
  evidence: Record<string, unknown>;
}) {
  const fundVal = str(evidence.fund_1y_pct);
  const catVal = str(evidence.category_avg_1y_pct);
  if (fundVal == null || catVal == null) return null;

  const { fund: fBar, category: cBar } = comparisonBars(fundVal, catVal);

  return (
    <div className="space-y-2 pt-1">
      <div className="text-xs font-medium text-[var(--ui-text-muted)]">
        Last 1 year
      </div>
      <div className="space-y-2">
        <div className="flex items-center gap-2 text-xs">
          <span className="w-16 shrink-0 text-[var(--ui-text-muted)]">
            This fund
          </span>
          <div
            aria-hidden="true"
            className="relative h-2 flex-1 rounded bg-[var(--ui-divider)]"
          >
            <span className="absolute left-1/2 top-0 bottom-0 w-px -translate-x-1/2 bg-[var(--ui-border-hover)] opacity-40" />
            <i
              data-testid="compare-fund"
              data-side={fBar.side}
              style={{
                width: `${fBar.width}%`,
                backgroundColor:
                  fBar.side === "loss" ? "var(--neg-text)" : "var(--pos-text)",
                ...(fBar.side === "loss" ? { right: "50%" } : { left: "50%" }),
              }}
              className="absolute top-0 bottom-0 rounded-sm"
            />
          </div>
          <span
            className="w-12 shrink-0 text-right font-semibold tabular-nums"
            style={{
              color:
                fBar.side === "loss" ? "var(--neg-text)" : "var(--pos-text)",
            }}
          >
            {formatSignedPercent(fundVal, 1)}
          </span>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <span className="w-16 shrink-0 text-[var(--ui-text-muted)]">
            Category
          </span>
          <div
            aria-hidden="true"
            className="relative h-2 flex-1 rounded bg-[var(--ui-divider)]"
          >
            <span className="absolute left-1/2 top-0 bottom-0 w-px -translate-x-1/2 bg-[var(--ui-border-hover)] opacity-40" />
            <i
              data-testid="compare-category"
              data-side={cBar.side}
              style={{
                width: `${cBar.width}%`,
                backgroundColor:
                  cBar.side === "loss" ? "var(--neg-text)" : "var(--pos-text)",
                ...(cBar.side === "loss" ? { right: "50%" } : { left: "50%" }),
              }}
              className="absolute top-0 bottom-0 rounded-sm"
            />
          </div>
          <span
            className="w-12 shrink-0 text-right font-semibold tabular-nums"
            style={{
              color:
                cBar.side === "loss" ? "var(--neg-text)" : "var(--pos-text)",
            }}
          >
            {formatSignedPercent(catVal, 1)}
          </span>
        </div>
      </div>
    </div>
  );
}

function HighExpenseVisual({
  evidence,
}: {
  evidence: Record<string, unknown>;
}) {
  const ter = str(evidence.ter);
  const avg = str(evidence.category_avg_ter);
  if (ter == null || avg == null) return null;

  const { tick, dot } = costScale(ter, avg);

  return (
    <div className="space-y-2 pt-1">
      <div
        aria-hidden="true"
        className="relative h-2 w-full rounded bg-[var(--ui-divider)]"
      >
        <i
          data-testid="cost-tick"
          style={{ left: `${tick}%` }}
          className="absolute top-0 bottom-0 w-0.5 -translate-x-1/2 bg-[var(--ui-text-muted)]"
        />
        <i
          data-testid="cost-dot"
          style={{ left: `${dot}%`, backgroundColor: "var(--warn-text)" }}
          className="absolute top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full"
        />
      </div>
      <div className="flex items-center justify-between text-xs text-[var(--ui-text-muted)]">
        <span>{`Category average ${formatPercent(avg, { digits: 2 })}`}</span>
        <span className="font-semibold text-[var(--warn-text)]">{`This fund ${formatPercent(ter, { digits: 2 })}`}</span>
      </div>
    </div>
  );
}

function ConcentrationVisual({
  evidence,
}: {
  evidence: Record<string, unknown>;
}) {
  const top5Pct = str(evidence.top5_pct);
  const holdingsAsOf = str(evidence.holdings_as_of);
  const stocks = parseStocks(evidence.stocks);
  const trend = concentrationTrend(evidence);

  return (
    <div className="space-y-3 pt-1">
      <div className="text-xs text-[var(--ui-text-muted)]">
        {`Approximate · ${formatDataDate("holdings", holdingsAsOf)}`}
      </div>

      <div className="flex flex-wrap items-baseline gap-2">
        {top5Pct != null ? (
          <span
            data-testid="concentration-pct"
            className="text-2xl font-bold text-[var(--ui-text)]"
          >
            {formatPercent(top5Pct, { digits: 0 })}
          </span>
        ) : null}
        <span className="text-xs text-[var(--ui-text-muted)]">
          {`of your portfolio value sits in just ${stocks.length} stocks`}
        </span>
      </div>

      {trend ? (
        <div className="flex items-center gap-2">
          <span
            data-testid="concentration-trend"
            className="rounded-full bg-[var(--warn-bg)] px-2 py-0.5 text-xs font-medium text-[var(--warn-text)]"
          >
            {trend.chip}
          </span>
          <span className="text-xs text-[var(--ui-text-muted)]">
            {trend.earlier}
          </span>
        </div>
      ) : null}

      {stocks.length > 0 ? (
        <div
          aria-hidden="true"
          className="flex h-2 w-full overflow-hidden rounded bg-[var(--ui-divider)]"
        >
          {stocks.map((stock, index) => {
            const colorVar = `var(--c${index + 1})`;
            return (
              <i
                key={stock.name}
                data-testid={`stock-segment-${index}`}
                data-color={colorVar}
                style={{
                  width: `${Number(stock.exposure)}%`,
                  backgroundColor: colorVar,
                }}
              />
            );
          })}
        </div>
      ) : null}

      {stocks.length > 0 ? (
        <ul className="flex flex-wrap gap-x-3 gap-y-1.5 text-xs text-[var(--ui-text-muted)]">
          {stocks.map((stock, index) => {
            const colorVar = `var(--c${index + 1})`;
            return (
              <li key={stock.name} className="flex items-center gap-1.5">
                <span
                  className="h-2 w-2 shrink-0 rounded-full"
                  style={{ backgroundColor: colorVar }}
                />
                <span>
                  {`${stock.name} `}
                  <strong className="font-semibold text-[var(--ui-text)]">
                    {formatPercent(stock.exposure, { digits: 1 })}
                  </strong>
                </span>
              </li>
            );
          })}
        </ul>
      ) : null}
    </div>
  );
}

function bandChipClass(band: string): string {
  switch (band) {
    case "Excellent":
    case "Good":
      return "bg-[var(--pos-bg)] text-[var(--pos-text)]";
    case "Below Average":
      return "bg-[var(--warn-bg)] text-[var(--warn-text)]";
    case "Weak":
      return "bg-[var(--neg-bg)] text-[var(--neg-text)]";
    default:
      return "bg-[var(--ui-card)] text-[var(--ui-text-muted)]";
  }
}

function WorthCard({ card }: { card: WorthCardOut }) {
  const score = scoreChip(card);
  const scoreValue = str(card.evidence.score);
  const headline = worthHeadline(card);
  const detail = worthDetail(card);

  const reasonLine =
    card.kind === "weak_fund" ? str(card.evidence.reason_line) : null;
  const dropLine =
    card.kind === "band_drop" ? str(card.evidence.drop_line) : null;
  const prevBand =
    card.kind === "band_drop" ? str(card.evidence.previous_band) : null;
  const currentBand =
    card.kind === "band_drop" ? str(card.evidence.band) : null;

  const isV2ScoreCard =
    (card.kind === "weak_fund" && reasonLine != null) ||
    card.kind === "band_drop";

  // Only cards about one named fund can open that fund's page; the cost and concentration links
  // stay greyed (their target, a cost comparison or a holdings view, does not exist yet).
  const reviewable =
    card.kind === "weak_fund" ||
    card.kind === "band_drop" ||
    card.kind === "underperforming";

  const linkText = isV2ScoreCard
    ? "Open fund"
    : card.kind === "weak_fund" || card.kind === "underperforming"
      ? "Review this fund"
      : card.kind === "high_expense"
        ? "See how costs compare"
        : "See what is driving it";

  return (
    <div
      data-testid={`worth-card-${card.kind}`}
      className="flex flex-col justify-between rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-4"
    >
      <div className="space-y-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-[var(--warn-bg)] px-2 py-0.5 text-xs font-medium text-[var(--warn-text)]">
            {worthChip(card.kind)}
          </span>
          {score ? (
            <span
              data-score-band={score.band}
              className={`rounded-full px-2 py-0.5 text-xs font-medium ${bandChipClass(score.band)}`}
            >
              {score.text}
            </span>
          ) : null}
          {score && scoreValue ? (
            <ScoreChip score={scoreValue} visible={true} />
          ) : null}
        </div>

        <h3 className="text-base font-semibold text-[var(--ui-text)]">
          {headline}
        </h3>

        {card.kind === "band_drop" && prevBand && currentBand ? (
          <div
            role="group"
            aria-label={`${prevBand} → ${currentBand}`}
            className="flex flex-wrap items-center gap-1.5"
          >
            <span
              data-testid="worth-card-band-from"
              className={`rounded-full px-2 py-0.5 text-xs font-medium ${bandChipClass(prevBand)}`}
            >
              {prevBand}
            </span>
            <ArrowRight
              size={12}
              className="text-[var(--ui-text-muted)]"
              aria-hidden="true"
            />
            <span
              data-testid="worth-card-band-to"
              className={`rounded-full px-2 py-0.5 text-xs font-medium ${bandChipClass(currentBand)}`}
            >
              {currentBand}
            </span>
          </div>
        ) : null}

        {reasonLine ? (
          <p
            data-testid="worth-card-reason"
            className="text-xs leading-relaxed text-[var(--ui-text-muted)]"
          >
            {reasonLine}
          </p>
        ) : dropLine ? (
          <p
            data-testid="worth-card-drop-line"
            className="text-xs leading-relaxed text-[var(--ui-text-muted)]"
          >
            {dropLine}
          </p>
        ) : detail ? (
          <p className="text-xs leading-relaxed text-[var(--ui-text-muted)]">
            {detail}
          </p>
        ) : null}

        {card.kind === "underperforming" ? (
          <UnderperformingVisual evidence={card.evidence} />
        ) : card.kind === "high_expense" ? (
          <HighExpenseVisual evidence={card.evidence} />
        ) : card.kind === "concentration" ? (
          <ConcentrationVisual evidence={card.evidence} />
        ) : null}
      </div>

      <div className="mt-4 flex items-center justify-between border-t border-[var(--ui-divider)] pt-3 text-xs">
        <span />
        {reviewable && card.scheme_id ? (
          isV2ScoreCard ? (
            <Link
              data-testid="worth-card-open-fund"
              to={paths.mutualFunds.fund(card.scheme_id)}
              className="inline-flex items-center gap-1 font-semibold text-[var(--pos-text)] hover:underline"
            >
              <span>{linkText}</span>
              <ArrowRight size={14} className="text-[var(--pos-text)]" aria-hidden="true" />
            </Link>
          ) : (
            <AppLink
              to={paths.mutualFunds.fund(card.scheme_id)}
              className="inline-flex items-center gap-1 font-semibold text-[var(--pos-text)] hover:underline"
            >
              <span>{linkText}</span>
              <ArrowRight size={14} className="text-[var(--pos-text)]" aria-hidden="true" />
            </AppLink>
          )
        ) : (
          <span
            aria-disabled="true"
            title="Coming soon"
            className="inline-flex cursor-not-allowed items-center gap-1 text-[var(--ui-disabled-text)]"
          >
            <span>{linkText}</span>
            <ArrowRight
              size={14}
              className="text-[var(--ui-text-muted)]"
              aria-hidden="true"
            />
          </span>
        )}
      </div>
    </div>
  );
}

export function WorthALook({ status, data }: WorthALookProps) {
  if (status === "loading") {
    return (
      <section
        role="status"
        aria-label="Loading worth a look"
        className="space-y-4"
      >
        <Skeleton className="h-6 w-32" />
        <div className="grid gap-3 md:grid-cols-3">
          <Skeleton className="h-44 w-full rounded-2xl" />
          <Skeleton className="h-44 w-full rounded-2xl" />
          <Skeleton className="h-44 w-full rounded-2xl" />
        </div>
      </section>
    );
  }

  if (status === "error" || !data) {
    return (
      <section className="space-y-2">
        <h3 className="text-base font-semibold text-[var(--ui-text)]">
          Worth a look
        </h3>
        <p className="text-sm text-[var(--ui-text-muted)]">
          Could not check right now.
        </p>
      </section>
    );
  }

  if (data.state === "unavailable") {
    return null;
  }

  if (data.state === "nothing_flagged") {
    return (
      <section className="space-y-2">
        <h3 className="text-base font-semibold text-[var(--ui-text)]">
          Worth a look
        </h3>
        <p className="text-sm text-[var(--ui-text-muted)]">
          Nothing needs attention.
        </p>
      </section>
    );
  }

  return (
    <section className="space-y-3">
      <h3 className="text-base font-semibold text-[var(--ui-text)]">
        Worth a look
      </h3>
      <div className="grid gap-3 md:grid-cols-3">
        {data.cards.map(card => (
          <WorthCard key={`${card.kind}-${card.rank}`} card={card} />
        ))}
      </div>
    </section>
  );
}
