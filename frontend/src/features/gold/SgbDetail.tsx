import { formatDate, formatGrams, formatPercent, formatRupees } from "../../lib/format";
import { goldDashboardCopy } from "./goldDashboardCopy";
import { goldDetailCopy } from "./goldDetailCopy";
import type { GoldHoldingDetail } from "./types";

export interface SgbDetailProps {
  data: GoldHoldingDetail;
  onCorrectPayment: () => void;
}

function toneClass(value: string | null): string {
  if (value == null) return "text-[var(--ui-text)]";
  return value.trim().startsWith("-") ? "text-[var(--neg-text)]" : "text-[var(--pos-text)]";
}

function formatScheduleSource(source: string): string {
  if (source === "schedule") return goldDetailCopy.sgb.sourceSchedule;
  if (source === "manual") return goldDetailCopy.sgb.sourceManual;
  return source;
}

export function SgbDetail({ data, onCorrectPayment }: SgbDetailProps) {
  const { holding, maturity_date, schedule } = data;
  const typeLabel =
    goldDashboardCopy.filters[holding.gold_type as keyof typeof goldDashboardCopy.filters] ??
    holding.gold_type;
  const ownerNames = holding.owners.map((owner) => owner.name).join(", ");

  const attributes: Array<{ label: string; value: string; tone?: string }> = [
    { label: goldDetailCopy.sgb.goldType, value: typeLabel },
    { label: goldDetailCopy.sgb.investmentName, value: holding.name },
    {
      label: goldDetailCopy.sgb.currentValue,
      value: holding.value == null ? goldDashboardCopy.dash : formatRupees(holding.value),
    },
    { label: goldDetailCopy.sgb.owner, value: ownerNames },
    {
      label: goldDetailCopy.sgb.profitLoss,
      value: holding.gain == null ? goldDashboardCopy.dash : formatRupees(holding.gain),
      tone: toneClass(holding.gain),
    },
    {
      label: goldDetailCopy.sgb.returnPct,
      value:
        holding.return_pct == null
          ? goldDashboardCopy.dash
          : formatPercent(holding.return_pct, { digits: 2 }),
      tone: toneClass(holding.return_pct),
    },
    {
      label: goldDetailCopy.sgb.investmentAmount,
      value: holding.invested == null ? goldDashboardCopy.dash : formatRupees(holding.invested),
    },
    { label: goldDetailCopy.sgb.quantity, value: formatGrams(holding.quantity) },
    {
      label: goldDetailCopy.sgb.xirr,
      value:
        holding.xirr == null ? goldDashboardCopy.dash : formatPercent(holding.xirr, { digits: 2 }),
    },
    ...(maturity_date != null
      ? [{ label: goldDetailCopy.sgb.maturity, value: formatDate(maturity_date) }]
      : []),
  ];

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 lg:col-span-2">
          <h2 className="mb-3 font-heading text-[length:var(--type-h2-size)] font-semibold text-[var(--ui-text)]">
            {goldDetailCopy.sgb.attrHeading}
          </h2>
          <dl className="grid grid-cols-1 gap-x-6 gap-y-3 sm:grid-cols-2">
            {attributes.map((attr) => (
              <div key={attr.label} className="flex flex-col gap-0.5 border-b border-[var(--ui-divider)] pb-2">
                <dt className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                  {attr.label}
                </dt>
                <dd
                  className={`text-[length:var(--type-data-size)] font-bold tabular-nums ${
                    attr.tone ?? "text-[var(--ui-text)]"
                  }`}
                >
                  {attr.value}
                </dd>
              </div>
            ))}
          </dl>
        </section>

        <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 space-y-3 self-start">
          <h2 className="font-heading text-[length:var(--type-h2-size)] font-semibold text-[var(--ui-text)]">
            {goldDetailCopy.sgb.interestHeading}
          </h2>
          {maturity_date != null && (
            <dl className="space-y-1">
              <div className="flex items-baseline justify-between gap-2 border-b border-[var(--ui-divider)] pb-2">
                <dt className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                  {goldDetailCopy.sgb.maturity}
                </dt>
                <dd
                  data-testid="gd-detail-maturity"
                  className="text-[length:var(--type-data-size)] font-bold tabular-nums text-[var(--ui-text)]"
                >
                  {formatDate(maturity_date)}
                </dd>
              </div>
            </dl>
          )}
          <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
            {goldDetailCopy.sgb.estimatedNote}{" "}
            <button
              type="button"
              onClick={onCorrectPayment}
              className="underline underline-offset-4 text-[var(--ui-text)] hover:text-[var(--pos-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {goldDetailCopy.sgb.correct}
            </button>
          </p>
        </section>
      </div>

      <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 overflow-x-auto">
        <table
          aria-label={goldDetailCopy.sgb.scheduleName}
          className="w-full border-collapse text-left text-[length:var(--type-caption-size)]"
        >
          <thead>
            <tr className="border-b border-[var(--ui-divider)] text-[var(--ui-text-muted)]">
              {goldDetailCopy.sgb.columns.map((col, idx) => (
                <th
                  key={col}
                  scope="col"
                  className={`px-3 py-2 font-bold uppercase tracking-wider ${idx === 1 ? "text-right" : ""}`}
                >
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {schedule.map((row) => {
              const isScheduleOk = row.source === "schedule" && row.received;
              return (
                <tr
                  key={`${row.date}-${row.source}`}
                  className="border-b border-[var(--ui-divider)] last:border-b-0"
                >
                  <td className="px-3 py-2.5 tabular-nums text-[var(--ui-text)]">
                    {formatDate(row.date)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-medium tabular-nums text-[var(--ui-text)]">
                    {formatRupees(row.amount)}
                  </td>
                  <td className="px-3 py-2.5">
                    <span
                      className={`inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 font-heading text-[length:var(--type-caption-size)] font-bold ${
                        isScheduleOk
                          ? "bg-[var(--pos-bg)] text-[var(--pos-text)]"
                          : "bg-[var(--ui-card)] text-[var(--ui-text-muted)]"
                      }`}
                    >
                      {formatScheduleSource(row.source)}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
    </div>
  );
}
