import { sumDecimalStrings } from "../../../lib/decimal";
import { formatRupees } from "../../../lib/format";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import { formatBareRupees, formatRatePercent } from "./taxGainsFormat";
import type { EstimateCardProps, EstimateKey } from "./taxGainsTypes";
import styles from "./taxGains.module.css";

const KEY_ORDER: EstimateKey[] = [
  "ltcg_above_exemption",
  "equity_stcg",
  "slab_gains",
  "surcharge",
  "cess",
];

// A missing rate (no tax rule for the year) must read as no rate, never as "0%".
function fillRate(template: string, rate: string | null | undefined): string {
  return rate ? template.replace("{rate}", formatRatePercent(rate)) : template.replace(/\s*(at\s+)?\{rate\}%/, "");
}

function labelForKey(
  key: EstimateKey,
  rate: string | null,
  data: EstimateCardProps["data"],
): string {
  switch (key) {
    case "ltcg_above_exemption":
      return fillRate(
        TAX_GAINS_COPY.ltAbove.replace("{exemption}", formatBareRupees(data.tiles.exemption)),
        rate ?? data.tiles.rates.equity_ltcg,
      );
    case "equity_stcg":
      return fillRate(TAX_GAINS_COPY.equitySt, rate ?? data.tiles.rates.equity_stcg);
    case "slab_gains":
      return rate
        ? TAX_GAINS_COPY.debtGainsAtRate.replace("{rate}", formatRatePercent(rate))
        : TAX_GAINS_COPY.debtGains;
    case "surcharge":
      return rate ? `Surcharge ${formatRatePercent(rate)}%` : "Surcharge";
    case "cess":
      return fillRate(TAX_GAINS_COPY.cess, rate ?? data.tiles.rates.cess);
  }
}

export function EstimateCard({ data }: EstimateCardProps) {
  const aggregatedLines = KEY_ORDER.flatMap((key) => {
    const matches = data.parts.flatMap((part) =>
      part.estimate.lines.filter((line) => line.key === key),
    );
    if (matches.length === 0) return [];
    const nonNullAmounts = matches
      .map((line) => line.amount)
      .filter((amount): amount is string => amount !== null);
    // A missing slab keeps the "Set your tax slab" link. Otherwise (Tax D4) a member whose
    // sales can't be worked out is left out and the others still add up.
    const slabMissing = key === "slab_gains" && data.parts.some((part) => part.estimate.slab_missing);
    const withheld = slabMissing || nonNullAmounts.length === 0;
    const amount = withheld ? null : sumDecimalStrings(nonNullAmounts);
    if (amount === null && !(key === "slab_gains" && data.slab_missing.length > 0)) {
      return [];
    }
    const rate = matches.find((line) => line.rate !== null)?.rate ?? null;
    return [{ key, amount, rate }];
  });

  const firstMissingMemberId = data.slab_missing[0]?.member_id ?? "";
  const surchargeNotice = data.parts.map((part) => part.estimate.surcharge_notice).find(Boolean);

  return (
    <div data-testid="mf-tg-estimate" data-mira-card="mf-tax-working" className={styles.card}>
      <h3 className={`${styles.h3} ${styles.estimateTitle}`}>{TAX_GAINS_COPY.estimate}</h3>

      {aggregatedLines.map((line) => (
        <div
          key={line.key}
          data-testid="mf-tg-estimate-line"
          data-key={line.key}
          className={styles.estimateRow}
        >
          <span>{labelForKey(line.key, line.rate, data)}</span>
          {line.key === "slab_gains" && line.amount === null ? (
            <a
              data-testid="mf-tg-slab-link"
              href={`/profile/tax?member=${encodeURIComponent(firstMissingMemberId)}`}
              className={styles.link}
            >
              {TAX_GAINS_COPY.setSlab}
            </a>
          ) : (
            <b className={styles.num}>{formatRupees(line.amount)}</b>
          )}
        </div>
      ))}

      {data.estimated_tax !== null && (
        <div className={styles.estimateTotal}>
          <b>{TAX_GAINS_COPY.tax}</b>
          <b className={styles.num}>{formatRupees(data.estimated_tax)}</b>
        </div>
      )}

      {surchargeNotice && (
        <div data-testid="mf-tg-estimate-surcharge-notice" className={styles.tileSub}>
          {surchargeNotice}
        </div>
      )}

      {data.realised_partial && (
        <div data-testid="mf-tg-estimate-partial" className={`${styles.tileSub} ${styles.partialNote}`}>
          {TAX_GAINS_COPY.estimatePartial}
        </div>
      )}
    </div>
  );
}
