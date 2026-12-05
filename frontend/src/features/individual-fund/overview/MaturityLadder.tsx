import { formatPercent } from "@/lib/format";
import {
  DEBT_CARD_TITLES,
  DEBT_LADDER_SUBTITLE,
  DEBT_REASON_COPY,
} from "../fundCopy";
import type { CompositionResponse } from "../types";

export interface MaturityLadderProps {
  composition: CompositionResponse;
}

const CARD_CLASS =
  "rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-4";

export function MaturityLadder({ composition }: MaturityLadderProps) {
  const rows = composition.allocation_maturity ?? [];

  if (rows.length === 0) {
    const note =
      composition.state_notes?.find(
        (n) => n.card === "allocation_maturity" || n.card === "composition"
      )?.sentence ?? DEBT_REASON_COPY.no_file_for_type;

    return (
      <section
        aria-labelledby="maturity-ladder-title"
        className={CARD_CLASS}
      >
        <div className="mb-3 flex items-baseline justify-between gap-2">
          <h3
            id="maturity-ladder-title"
            className="text-base font-semibold text-[var(--ui-text)]"
          >
            {DEBT_CARD_TITLES.maturity}
          </h3>
          <span className="text-xs text-[var(--ui-text-muted)]">
            {DEBT_LADDER_SUBTITLE}
          </span>
        </div>
        <p className="text-sm text-[var(--ui-text-muted)]">{note}</p>
      </section>
    );
  }

  return (
    <section
      aria-labelledby="maturity-ladder-title"
      className={CARD_CLASS}
    >
      <div className="mb-3 flex items-baseline justify-between gap-2">
        <h3
          id="maturity-ladder-title"
          className="text-base font-semibold text-[var(--ui-text)]"
        >
          {DEBT_CARD_TITLES.maturity}
        </h3>
        <span className="text-xs text-[var(--ui-text-muted)]">
          {DEBT_LADDER_SUBTITLE}
        </span>
      </div>

      <ul className="space-y-[11px]">
        {rows.map((row) => {
          const barWidth = Math.min(100, Number(row.percentage) * 2);
          return (
            <li key={row.key} data-testid="debt-fund-ladder-row">
              <div className="mb-[5px] flex items-center justify-between text-xs">
                <span className="inline-flex items-center gap-2">
                  <span
                    className="h-2 w-2 shrink-0 rounded-full"
                    style={{ background: "var(--c3)" }}
                    aria-hidden="true"
                  />
                  <span className="font-semibold text-[var(--ui-text)]">
                    {row.label}
                  </span>
                </span>
                <span className="font-bold tabular-nums text-[var(--ui-text)]">
                  {formatPercent(row.percentage, { digits: 0 })}
                </span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded bg-[var(--ui-card)]">
                <div
                  className="h-full rounded"
                  style={{
                    width: `${barWidth}%`,
                    background: "var(--c3)",
                  }}
                />
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
