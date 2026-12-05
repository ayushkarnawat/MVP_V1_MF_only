import { useState } from "react";
import { formatDecimal, sumDecimalStrings } from "../../../lib/decimal";
import { formatPercent, formatRupees } from "../../../lib/format";
import { YOUR_DEBT_COPY } from "../mfCopy";
import type { DebtCreditFundRow, DebtLookThrough } from "../types";
import { DebtDrill } from "./DebtDrill";

type DebtView = (typeof YOUR_DEBT_COPY.views)[number];

const TYPE_SLOTS = [
  "var(--c2)",
  "var(--c1)",
  "var(--c3)",
  "var(--c4)",
  "var(--c6)",
  "var(--c5)",
  "var(--c7)",
] as const;

function formatDebtCompactRupees(value: string | null | undefined): string {
  if (value == null) return YOUR_DEBT_COPY.unknown;
  const match = String(value).trim().match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return YOUR_DEBT_COPY.unknown;
  let whole = BigInt(match[2]);
  const frac = match[3] ?? "";
  if (frac.length > 0 && frac[0] >= "5") {
    whole += 1n;
  }
  if (whole < 100000n) {
    return formatRupees(value);
  }
  const prefix = whole > 0n && match[1] === "-" ? "-₹" : "₹";
  if (whole < 10000000n) {
    const rem = whole % 10000n;
    const tenths = whole / 10000n + (rem >= 5000n ? 1n : 0n);
    if (tenths < 1000n) {
      return `${prefix}${tenths / 10n}.${tenths % 10n} L`;
    }
  }
  const remCr = whole % 1000000n;
  const tenthsCr = whole / 1000000n + (remCr >= 500000n ? 1n : 0n);
  return `${prefix}${tenthsCr / 10n}.${tenthsCr % 10n} Cr`;
}

function aaaAndSovereignPct(data: DebtLookThrough): string {
  const parts = data.by_rating
    .filter(r => r.key === "sovereign" || r.key === "aaa_a1plus")
    .map(r => r.percentage);
  if (parts.length === 0) return YOUR_DEBT_COPY.unknown;
  return formatPercent(sumDecimalStrings(parts), { digits: 0 });
}

function formatRateShock(value: string | null): string {
  if (value == null) return YOUR_DEBT_COPY.unknown;
  const formatted = formatRupees(value);
  if (formatted === YOUR_DEBT_COPY.unknown) return YOUR_DEBT_COPY.unknown;
  const normalized = formatted.startsWith("-") ? `−${formatted.slice(1)}` : formatted;
  return `${YOUR_DEBT_COPY.approximate} ${normalized}`;
}

export interface DebtCardProps {
  data: DebtLookThrough | null | undefined;
  creditFunds?: DebtCreditFundRow[];
}

export function DebtCard({ data, creditFunds }: DebtCardProps) {
  const [view, setView] = useState<DebtView>(YOUR_DEBT_COPY.views[0]);

  if (!data) return null;

  const totalDebtValue = sumDecimalStrings(data.by_type.map(row => row.value));
  const missingFmp = Math.max(0, data.coverage.funds_total - data.coverage.funds_looked_through);
  const subtitle = missingFmp === 0 ? YOUR_DEBT_COPY.subtitleComplete(
    formatDebtCompactRupees(totalDebtValue),
    data.coverage.funds_total,
    data.coverage.funds_looked_through
  ) : YOUR_DEBT_COPY.subtitle(
    formatDebtCompactRupees(totalDebtValue),
    data.coverage.funds_total,
    data.coverage.funds_looked_through,
    missingFmp
  );

  const isCredit = view === YOUR_DEBT_COPY.views[1];
  const isType = view === YOUR_DEBT_COPY.views[0];
  const isMaturity = view === YOUR_DEBT_COPY.views[2];
  const rows = isMaturity ? data.by_maturity ?? [] : data.by_type;
  const title = isCredit ? YOUR_DEBT_COPY.drillTitle : YOUR_DEBT_COPY.title;

  const tiles: ReadonlyArray<{ label: string; value: string; negative?: boolean }> = [
    {
      label: YOUR_DEBT_COPY.tiles[0],
      value: data.weighted_ytm != null ? formatPercent(data.weighted_ytm, { digits: 2 }) : YOUR_DEBT_COPY.unknown,
    },
    {
      label: YOUR_DEBT_COPY.tiles[1],
      value: data.weighted_modified_duration != null ? `${formatDecimal(data.weighted_modified_duration)} ${YOUR_DEBT_COPY.years}` : YOUR_DEBT_COPY.unknown,
    },
    {
      label: YOUR_DEBT_COPY.tiles[2],
      value: aaaAndSovereignPct(data),
    },
    {
      label: YOUR_DEBT_COPY.tiles[3],
      value: formatRateShock(data.rate_shock_1pct),
      negative: data.rate_shock_1pct != null,
    },
  ];

  return (
    <section
      data-testid="debt-card"
      className="rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-5"
    >
      <div className="mb-3.5 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-[var(--ui-text)]">{title}</h3>
          <p className="mt-0.5 text-xs text-[var(--ui-text-muted)]">{subtitle}</p>
        </div>

        <div
          role="group"
          aria-label={YOUR_DEBT_COPY.title}
          className="inline-flex rounded-lg border border-[var(--ui-divider)] p-0.5"
        >
          {YOUR_DEBT_COPY.views.map(option => {
            const active = view === option;
            return (
              <button
                key={option}
                type="button"
                aria-pressed={active}
                data-clickable=""
                data-effect="switch"
                onClick={() => setView(option)}
                className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                  active
                    ? "bg-[var(--ui-card)] text-[var(--ui-text)] shadow-sm"
                    : "text-[var(--ui-text-muted)] hover:text-[var(--ui-text)]"
                }`}
              >
                {option}
              </button>
            );
          })}
        </div>
      </div>

      <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {tiles.map(tile => (
          <div
            key={tile.label}
            data-testid="debt-card-tile"
            className="rounded-[12px] border border-[var(--ui-divider)] px-[14px] py-[12px]"
          >
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[var(--ui-text-muted)]">
              {tile.label}
            </div>
            <div
              className={`mt-1 text-[19px] font-semibold leading-tight tabular-nums ${
                tile.negative ? "text-[var(--neg-text)]" : "text-[var(--ui-text)]"
              }`}
            >
              {tile.value}
            </div>
          </div>
        ))}
      </div>

      {(isType || isMaturity) && (
        <div className="flex flex-col gap-[11px]">
          {rows.map((row, idx) => {
            const color = TYPE_SLOTS[idx % TYPE_SLOTS.length];
            const barWidth = Math.min(100, Math.max(0, Number(row.percentage) * 3));
            return (
              <div key={row.key} data-testid="debt-card-bar">
                <div className="mb-[5px] flex items-center justify-between text-xs">
                  <span className="inline-flex items-center gap-2">
                    <span
                      aria-hidden="true"
                      style={{ backgroundColor: color }}
                      className="inline-block h-2.5 w-2.5 shrink-0 rounded-full"
                    />
                    <span className="font-semibold text-[var(--ui-text)]">{row.label}</span>
                  </span>
                  <span className="font-bold tabular-nums text-[var(--ui-text)]">
                    {"value" in row && typeof row.value === "string" && <>{formatDebtCompactRupees(row.value)} · </>}{formatPercent(row.percentage, { digits: 0 })}
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--ui-divider)]">
                  <div
                    style={{ width: `${barWidth}%`, backgroundColor: color }}
                    className="h-full rounded-full"
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}

      {isMaturity && rows.length === 0 && (
        <p className="text-sm text-[var(--ui-text-muted)]">{YOUR_DEBT_COPY.maturityEmpty}</p>
      )}

      {isCredit && <DebtDrill data={data} funds={creditFunds ?? data.credit_funds} showTitle={false} />}

      <p className="mt-4 text-xs text-[var(--ui-text-muted)]">{YOUR_DEBT_COPY.rateNote}</p>
    </section>
  );
}
