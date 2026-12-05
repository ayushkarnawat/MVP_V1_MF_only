import {
  CREDIT_SPREAD_NOTE,
  DEBT_RATE_PRESETS,
  DEBT_SCENARIO_COPY,
  DEBT_SCENARIO_TYPE_LABELS,
} from "@/lib/debtScenarioCopy";
import type { CrisisDebtFields, DebtScenarioFields, RateChangePP } from "@/lib/debtScenarioTypes";
import { DEBT_DETAIL_LABELS } from "@/features/individual-fund/fundCopy";
import { compareDecimalStrings, formatDecimal } from "@/lib/decimal";
import { formatCompactRupees, formatPercent, formatRupees } from "@/lib/format";

export interface DebtScenarioFundLike extends CrisisDebtFields {
  scheme_id: string;
  scheme_name: string;
  pct: string | null;
}

export interface DebtScenarioResultLike extends DebtScenarioFields {
  scenario: { name: string };
  by_fund: DebtScenarioFundLike[];
}

export interface DebtScenarioCardsProps {
  result: DebtScenarioResultLike;
  onRateChange?: (ratePp: RateChangePP) => void;
  refreshing?: boolean;
  showCrisisTitle?: boolean;
}

const CARD =
  "min-w-0 rounded-[14px] border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-5 shadow-sm";
const FOCUS =
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ui-focus)]";

function isNumericString(value: string | null | undefined): value is string {
  return value != null && /^[+-]?\d+(\.\d*)?$/.test(value.trim());
}

function toneClass(value: string | null | undefined): string {
  if (!isNumericString(value)) return "text-[var(--ui-text)]";
  const cmp = compareDecimalStrings(value.trim(), "0");
  if (cmp > 0) return "text-[var(--pos-text)]";
  if (cmp < 0) return "text-[var(--neg-text)]";
  return "text-[var(--ui-text)]";
}

function signedPct(value: string | null | undefined): string {
  if (value == null) return "—";
  const formatted = formatPercent(value, { digits: 1, signed: true });
  return formatted === "—" ? "—" : formatted.replaceAll("-", "−");
}

function signedRupees(value: string | null | undefined): string {
  if (value == null) return "—";
  const formatted = formatRupees(value);
  if (formatted === "—" || formatted === "₹0") return formatted;
  if (formatted.startsWith("-")) return `−${formatted.slice(1)}`;
  return `+${formatted}`;
}

function formatYears(value: string | null | undefined): string {
  if (!isNumericString(value)) return "—";
  return `${formatDecimal(value)} ${DEBT_DETAIL_LABELS.years}`;
}

function formatSpread(spreadPp: string): string {
  if (!isNumericString(spreadPp)) return "—";
  const formatted = formatPercent(spreadPp, { digits: 2, signed: true });
  return formatted === "—" ? "—" : formatted.replaceAll("-", "−");
}

function isActiveRate(current: string | null | undefined, preset: RateChangePP): boolean {
  if (!isNumericString(current)) return false;
  return compareDecimalStrings(current.trim(), preset) === 0;
}

export function DebtScenarioCards({
  result,
  onRateChange,
  refreshing = false,
  showCrisisTitle = true,
}: DebtScenarioCardsProps) {
  const rows = result.debt_rows ?? [];
  const hasRows = rows.length > 0;

  const creditRows = result.credit_rows ?? [];
  const crisisFunds = result.by_fund.filter(
    fund => fund.basis != null || fund.basis_label != null,
  );
  const showSideCards = (hasRows && creditRows.length > 0) || crisisFunds.length > 0;
  if (!hasRows && crisisFunds.length === 0) {
    return null;
  }

  return (
    <div className={`space-y-4 transition-opacity ${refreshing ? "opacity-60" : ""}`}>
      {hasRows && <section className={CARD}>
        <div className="mb-3 flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <h3 className="font-heading text-[15px] font-semibold text-[var(--ui-text)]">
              {DEBT_SCENARIO_COPY.rateTitle}
            </h3>
            <p className="mt-0.5 text-xs text-[var(--ui-text-muted)]">
              {DEBT_SCENARIO_COPY.rateExplanation}
            </p>
          </div>
          <div
            role="group"
            aria-label={DEBT_SCENARIO_COPY.rateTitle}
            data-testid="debt-scenario-rate-switch"
            className="inline-flex gap-0.5 rounded-[10px] border border-[var(--ui-divider)] bg-[var(--ui-card)] p-[3px]"
          >
            {DEBT_RATE_PRESETS.map(preset => {
              const active = isActiveRate(result.rate_change_pp, preset.value);
              return (
                <button
                  key={preset.value}
                  type="button"
                  aria-pressed={active}
                  data-clickable="true"
                  data-effect="rate-switch"
                  disabled={refreshing}
                  onClick={() => onRateChange?.(preset.value)}
                  className={`rounded-lg px-3 py-1 text-[13px] transition-colors ${FOCUS} ${
                    active
                      ? "bg-[var(--ui-elevated)] font-semibold text-[var(--ui-text)] shadow-sm"
                      : "font-medium text-[var(--ui-text-muted)] hover:text-[var(--ui-text)]"
                  }`}
                >
                  {preset.label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table
            data-testid="debt-scenario-rate-table"
            className="w-full border-collapse text-[13px]"
          >
            <thead>
              <tr>
                {DEBT_SCENARIO_COPY.headers.map((header, index) => (
                  <th
                    key={header}
                    scope="col"
                    className={`whitespace-nowrap border-b border-[var(--ui-divider)] px-2.5 py-2 text-[11px] font-semibold uppercase tracking-[0.05em] text-[var(--ui-text-muted)] ${
                      index >= 2 ? "text-right" : "text-left"
                    }`}
                  >
                    {header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map(row => {
                const noDuration =
                  row.basis === "assumption_no_duration" || row.modified_duration === null;
                return (
                  <tr
                    key={row.scheme_id}
                    data-testid="debt-scenario-row"
                    className="border-b border-[var(--ui-divider)] last:border-b-0"
                  >
                    <td className="px-2.5 py-2.5 font-semibold text-[var(--ui-text)]">
                      {row.name}
                    </td>
                    <td className="px-2.5 py-2.5">
                      {row.debt_type !== null && (
                        <span className="inline-flex items-center whitespace-nowrap rounded-full bg-[var(--ui-row-hover)] px-2.5 py-0.5 text-xs font-semibold text-[var(--ui-text-muted)]">
                          {DEBT_SCENARIO_TYPE_LABELS[row.debt_type] ?? row.debt_type}
                        </span>
                      )}
                    </td>
                    <td className="px-2.5 py-2.5 text-right tabular-nums text-[var(--ui-text)]">
                      {formatYears(row.modified_duration)}
                    </td>
                    <td className="px-2.5 py-2.5 text-right tabular-nums text-[var(--ui-text)]">
                      {formatCompactRupees(row.value)}
                    </td>
                    {noDuration ? (
                      <td className="px-2.5 py-2.5 text-right text-xs text-[var(--ui-text-muted)]">
                        {DEBT_SCENARIO_COPY.noDuration}
                      </td>
                    ) : (
                      <td
                        className={`px-2.5 py-2.5 text-right tabular-nums ${toneClass(row.move_pct)}`}
                      >
                        {signedPct(row.move_pct)}
                      </td>
                    )}
                    <td
                      className={`px-2.5 py-2.5 text-right font-semibold tabular-nums ${toneClass(row.move_rupees)}`}
                    >
                      {signedRupees(row.move_rupees)}
                    </td>
                  </tr>
                );
              })}

              {result.debt_total != null && (
                <tr
                  data-testid="debt-scenario-total"
                  className="border-t border-[var(--ui-divider)]"
                >
                  <td className="px-2.5 py-2.5 font-bold text-[var(--ui-text)]">
                    {DEBT_SCENARIO_COPY.total}
                  </td>
                  <td className="px-2.5 py-2.5" />
                  <td className="px-2.5 py-2.5 text-right tabular-nums text-[var(--ui-text)]">
                    {formatYears(result.debt_total.modified_duration)}
                  </td>
                  <td className="px-2.5 py-2.5 text-right tabular-nums text-[var(--ui-text)]">
                    {formatCompactRupees(result.debt_total.value)}
                  </td>
                  <td
                    className={`px-2.5 py-2.5 text-right tabular-nums ${toneClass(result.debt_total.move_pct)}`}
                  >
                    {signedPct(result.debt_total.move_pct)}
                  </td>
                  <td
                    className={`px-2.5 py-2.5 text-right font-bold tabular-nums ${toneClass(result.debt_total.move_rupees)}`}
                  >
                    {signedRupees(result.debt_total.move_rupees)}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>}

      {showSideCards && (
        <div className="grid grid-cols-1 items-start gap-4 md:grid-cols-2">
          {hasRows && creditRows.length > 0 && (
            <section className={CARD}>
              <h3 className="mb-2 font-heading text-[15px] font-semibold text-[var(--ui-text)]">
                {DEBT_SCENARIO_COPY.creditTitle}
              </h3>
              <div>
                {creditRows.map(row => (
                  <div
                    key={row.rating_bucket}
                    data-testid="debt-scenario-credit-row"
                    className="flex items-center justify-between gap-3 border-b border-[var(--ui-divider)] py-2.5 text-[13.5px] last:border-b-0"
                  >
                    <span className="min-w-0">
                      <span className="text-[var(--ui-text)]">{row.label}</span>{" "}
                      <span className="text-xs tabular-nums text-[var(--ui-text-muted)]">
                        {DEBT_SCENARIO_COPY.spread} {formatSpread(row.spread_pp)}
                      </span>
                    </span>
                    <strong
                      className={`shrink-0 font-semibold tabular-nums ${toneClass(row.move_rupees)}`}
                    >
                      {signedRupees(row.move_rupees)}
                    </strong>
                  </div>
                ))}
              </div>
              {CREDIT_SPREAD_NOTE && (
                <p className="mt-1.5 text-xs text-[var(--ui-text-muted)]">{CREDIT_SPREAD_NOTE}</p>
              )}
            </section>
          )}

          {crisisFunds.length > 0 && (
            <section className={CARD}>
              {showCrisisTitle && (
                <h3 className="mb-2 font-heading text-[15px] font-semibold text-[var(--ui-text)]">
                  {result.scenario.name}
                </h3>
              )}
              <div>
                {crisisFunds.map(fund => {
                  const basisNote =
                    fund.basis === "own_nav"
                      ? (fund.basis_label ?? DEBT_SCENARIO_COPY.ownNav)
                      : fund.basis_label;
                  return (
                    <div
                      key={fund.scheme_id}
                      className="flex items-center justify-between gap-3 border-b border-[var(--ui-divider)] py-2.5 text-[13.5px] last:border-b-0"
                    >
                      <div className="min-w-0">
                        <div className="font-semibold text-[var(--ui-text)]">
                          {fund.scheme_name}
                        </div>
                        {basisNote && (
                          <div
                            data-testid="debt-scenario-basis-note"
                            className="text-xs text-[var(--ui-text-muted)]"
                          >
                            {basisNote}
                          </div>
                        )}
                      </div>
                      <strong
                        className={`shrink-0 font-semibold tabular-nums ${toneClass(fund.pct)}`}
                      >
                        {signedPct(fund.pct)}
                      </strong>
                    </div>
                  );
                })}
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
