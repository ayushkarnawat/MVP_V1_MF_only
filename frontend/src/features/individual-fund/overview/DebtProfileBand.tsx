import { formatDate, formatPercent } from "@/lib/format";
import { formatDecimal } from "@/lib/decimal";
import {
  DEBT_BASIS_LABELS,
  DEBT_DETAIL_LABELS,
  DEBT_PRC_RISK_WORDS,
  DEBT_RISKOMETER_WORDS,
  DEBT_CARD_TITLES,
  DEBT_PROFILE_LABELS,
  DEBT_REASON_COPY,
  debtPrcSentence,
} from "../fundCopy";
import type { CompositionResponse } from "../types";

export interface DebtProfileBandProps {
  composition: CompositionResponse;
}

const PRC_CREDITS = ["A", "B", "C"] as const;
const PRC_RATES = ["I", "II", "III"] as const;
const CARD_CLASS =
  "rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-4";

function formatBasisChip(
  basis: "file_footer" | "factsheet" | "computed" | null | undefined,
  asOf: string | null | undefined
): string | null {
  if (basis === "computed") return DEBT_BASIS_LABELS.computed;
  if (basis === "factsheet") return DEBT_BASIS_LABELS.factsheet;
  if (asOf) {
    const formatted = formatDate(asOf);
    if (formatted !== DEBT_DETAIL_LABELS.missing) return formatted;
  }
  if (basis === "file_footer") return DEBT_BASIS_LABELS.file_footer;
  return null;
}

function headerBasisLine(composition: CompositionResponse): string | null {
  const dp = composition.debt_profile;
  if (!dp) return null;
  const dpBasis = dp.basis ?? {};
  const dpAsOf = dp.as_of ?? {};
  const keys = Object.keys(dpBasis);
  const firstKey = keys.find((k) => dpBasis[k] != null);
  const basis = firstKey ? dpBasis[firstKey] : null;
  const asOf = (firstKey ? dpAsOf[firstKey] : null) ?? composition.holdings_as_of;
  if (!basis) return null;
  const label = DEBT_BASIS_LABELS[basis];
  const dateStr = formatDate(asOf);
  return dateStr !== DEBT_DETAIL_LABELS.missing ? `${label}, ${dateStr}` : label;
}

function noteSentence(
  composition: CompositionResponse,
  cards: string[],
  fallback: string
): string {
  // Search in the order of `cards`, most specific card first (a prc note beats the shared debt_profile one).
  for (const card of cards) {
    const match = composition.state_notes?.find((n) => n.card === card);
    if (match) return match.sentence;
  }
  return fallback;
}

export function DebtProfileBand({ composition }: DebtProfileBandProps) {
  const dp = composition.debt_profile;
  const dpBasis = dp?.basis ?? {};
  const dpAsOf = dp?.as_of ?? {};

  if (!dp) {
    return (
      <section
        aria-labelledby="debt-profile-title"
        data-testid="debt-fund-profile-band"
        className={CARD_CLASS}
      >
        <div className="mb-3 flex items-center justify-between gap-2">
          <h3
            id="debt-profile-title"
            className="text-base font-semibold text-[var(--ui-text)]"
          >
            {DEBT_CARD_TITLES.profile}
          </h3>
        </div>
        <p className="text-sm text-[var(--ui-text-muted)]">
          {noteSentence(
            composition,
            ["debt_profile", "composition"],
            DEBT_REASON_COPY.no_file_for_type
          )}
        </p>
      </section>
    );
  }

  const prcCell =
    dp.prc_credit_class != null && dp.prc_rate_class != null
      ? `${PRC_CREDITS[dp.prc_credit_class - 1] ?? ""}-${PRC_RATES[dp.prc_rate_class - 1] ?? ""}`
      : null;

  const isLiquid =
    composition.allocation_maturity?.some((row) => row.key.includes("days")) ??
    false;

  const prcSentence =
    !isLiquid &&
    prcCell &&
    dp.prc_credit_class != null &&
    dp.prc_rate_class != null &&
    DEBT_PRC_RISK_WORDS[dp.prc_credit_class - 1] &&
    DEBT_PRC_RISK_WORDS[dp.prc_rate_class - 1]
      ? debtPrcSentence(
          prcCell,
          DEBT_PRC_RISK_WORDS[dp.prc_credit_class - 1],
          DEBT_PRC_RISK_WORDS[dp.prc_rate_class - 1]
        )
      : null;

  const riskometerWord =
    dp.riskometer != null ? DEBT_RISKOMETER_WORDS[dp.riskometer - 1] ?? null : null;

  const cells: {
    key: string;
    label: string;
    value: string | null;
    basisKey: string;
    reasonCards: string[];
  }[] = [
    {
      key: "ytm",
      label: DEBT_PROFILE_LABELS.ytm,
      value: dp.ytm != null ? formatPercent(dp.ytm, { digits: 2 }) : null,
      basisKey: "ytm",
      reasonCards: ["ytm", "debt_profile"],
    },
    {
      key: "modified_duration",
      label: DEBT_PROFILE_LABELS.modified_duration,
      value:
        dp.modified_duration != null
          ? `${formatDecimal(dp.modified_duration)} ${DEBT_DETAIL_LABELS.years}`
          : null,
      basisKey: "modified_duration",
      reasonCards: ["modified_duration", "debt_profile"],
    },
    {
      key: "macaulay_duration",
      label: DEBT_PROFILE_LABELS.macaulay_duration,
      value:
        dp.macaulay_duration != null
          ? `${formatDecimal(dp.macaulay_duration)} ${DEBT_DETAIL_LABELS.years}`
          : null,
      basisKey: "macaulay_duration",
      reasonCards: ["macaulay_duration", "debt_profile"],
    },
    {
      key: "average_maturity",
      label: DEBT_PROFILE_LABELS.average_maturity,
      value:
        dp.average_maturity != null
          ? `${formatDecimal(dp.average_maturity)} ${DEBT_DETAIL_LABELS.years}`
          : null,
      basisKey: "average_maturity",
      reasonCards: ["average_maturity", "debt_profile"],
    },
    {
      key: "prc",
      label: DEBT_PROFILE_LABELS.prc,
      value: prcCell,
      basisKey: "prc_rate_class",
      reasonCards: ["prc", "debt_profile"],
    },
    {
      key: "riskometer",
      label: DEBT_PROFILE_LABELS.riskometer,
      value: riskometerWord,
      basisKey: "riskometer",
      reasonCards: ["riskometer", "debt_profile"],
    },
  ];

  const basisLine = headerBasisLine(composition);

  return (
    <section
      aria-labelledby="debt-profile-title"
      data-testid="debt-fund-profile-band"
      className={CARD_CLASS}
    >
      <div className="mb-3 flex items-baseline justify-between gap-2">
        <h3
          id="debt-profile-title"
          className="text-base font-semibold text-[var(--ui-text)]"
        >
          {DEBT_CARD_TITLES.profile}
        </h3>
        {basisLine ? (
          <span className="text-right text-xs text-[var(--ui-text-muted)]">
            {basisLine}
          </span>
        ) : null}
      </div>

      <div className="grid grid-cols-3 gap-x-[18px] gap-y-[14px]">
        {cells.map((cell) => {
          const basis =
            cell.key === "prc"
              ? (dpBasis.prc_rate_class ?? dpBasis.prc_credit_class)
              : dpBasis[cell.basisKey];
          const asOf =
            cell.key === "prc"
              ? (dpAsOf.prc_rate_class ?? dpAsOf.prc_credit_class)
              : dpAsOf[cell.basisKey];
          const chipText = formatBasisChip(basis, asOf);
          const missingReason =
            cell.value === null
              ? noteSentence(composition, cell.reasonCards, "")
              : null;

          return (
            <div key={cell.key} data-testid="debt-fund-profile-cell">
              <div className="text-[11px] font-medium uppercase tracking-wide text-[var(--ui-text-muted)]">
                {cell.label}
              </div>
              {cell.value !== null ? (
                <div className="mt-[3px] text-[18px] font-semibold tabular-nums text-[var(--ui-text)]">
                  {cell.value}
                </div>
              ) : (
                <div className="mt-[3px]">
                  <div className="text-[18px] font-semibold text-[var(--ui-text-muted)]">
                    {DEBT_DETAIL_LABELS.unknown}
                  </div>
                  {missingReason ? (
                    <p className="mt-0.5 text-xs text-[var(--ui-text-muted)]">
                      {missingReason}
                    </p>
                  ) : null}
                </div>
              )}
              {chipText ? (
                <span
                  data-testid="debt-fund-basis-chip"
                  className="mt-1 inline-block rounded bg-[var(--ui-card)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--ui-text-muted)]"
                >
                  {chipText}
                </span>
              ) : null}
            </div>
          );
        })}
      </div>

      {prcSentence ? (
        <p className="mt-3 text-xs text-[var(--ui-text-muted)]">
          {prcSentence}
        </p>
      ) : null}
    </section>
  );
}
