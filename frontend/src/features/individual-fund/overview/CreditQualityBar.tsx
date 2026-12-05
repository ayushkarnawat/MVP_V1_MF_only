import { formatPercent } from "@/lib/format";
import {
  DEBT_CARD_TITLES,
  DEBT_CREDIT_SUBTITLE,
  DEBT_REASON_COPY,
} from "../fundCopy";
import type { CompositionResponse } from "../types";

export interface CreditQualityBarProps {
  composition: CompositionResponse;
}

const BUCKET_COLOR: Record<string, string> = {
  sovereign: "var(--c2)",
  aaa_a1plus: "var(--c1)",
  aa: "var(--c3)",
  a_and_below: "var(--nt)",
  cash: "var(--c6)",
  unrated: "var(--ui-text-muted)",
};

const CARD_CLASS =
  "rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-4";

export function CreditQualityBar({ composition }: CreditQualityBarProps) {
  const rows = composition.allocation_rating ?? [];

  if (rows.length === 0) {
    const note =
      composition.state_notes?.find(
        (n) => n.card === "allocation_rating" || n.card === "composition"
      )?.sentence ?? DEBT_REASON_COPY.no_file_for_type;

    return (
      <section
        aria-labelledby="credit-quality-title"
        className={CARD_CLASS}
      >
        <div className="mb-3 flex items-baseline justify-between gap-2">
          <h3
            id="credit-quality-title"
            className="text-base font-semibold text-[var(--ui-text)]"
          >
            {DEBT_CARD_TITLES.credit}
          </h3>
          <span className="text-xs text-[var(--ui-text-muted)]">
            {DEBT_CREDIT_SUBTITLE}
          </span>
        </div>
        <p className="text-sm text-[var(--ui-text-muted)]">{note}</p>
      </section>
    );
  }

  const barSummary = rows
    .map((row) => `${row.label} ${formatPercent(row.percentage, { digits: 0 })}`)
    .join(", ");

  return (
    <section
      aria-labelledby="credit-quality-title"
      className={CARD_CLASS}
    >
      <div className="mb-3 flex items-baseline justify-between gap-2">
        <h3
          id="credit-quality-title"
          className="text-base font-semibold text-[var(--ui-text)]"
        >
          {DEBT_CARD_TITLES.credit}
        </h3>
        <span className="text-xs text-[var(--ui-text-muted)]">
          {DEBT_CREDIT_SUBTITLE}
        </span>
      </div>

      <div
        role="img"
        aria-label={barSummary}
        data-testid="debt-fund-credit-bar"
        className="flex h-[14px] w-full overflow-hidden rounded-[7px] bg-[var(--ui-card)]"
      >
        {rows.map((row) => (
          <i
            key={row.key}
            title={row.label}
            style={{
              width: `${row.percentage}%`,
              background: BUCKET_COLOR[row.key] ?? "var(--ui-text-muted)",
            }}
          />
        ))}
      </div>

      <div className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1.5 text-xs text-[var(--ui-text)]">
        {rows.map((row) => (
          <span key={row.key} className="inline-flex items-center gap-1.5">
            <span
              className="h-2 w-2 shrink-0 rounded-full"
              style={{
                background: BUCKET_COLOR[row.key] ?? "var(--ui-text-muted)",
              }}
              aria-hidden="true"
            />
            <span>{row.label}</span>
            <b className="font-semibold tabular-nums">{formatPercent(row.percentage, { digits: 0 })}</b>
          </span>
        ))}
      </div>
    </section>
  );
}
