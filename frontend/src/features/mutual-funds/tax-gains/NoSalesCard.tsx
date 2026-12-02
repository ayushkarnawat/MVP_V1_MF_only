import { ReceiptText } from "lucide-react";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import type { NoSalesCardProps } from "./taxGainsTypes";
import styles from "./taxGains.module.css";

export function NoSalesCard({ taxYear, availableYears, onYearChange }: NoSalesCardProps) {
  const prevYear = [...availableYears]
    .filter((year) => year < taxYear)
    .sort((a, b) => (a > b ? -1 : a < b ? 1 : 0))[0];

  return (
    <div data-testid="mf-tg-no-sales" className={`${styles.card} ${styles.noSales}`}>
      <span className={styles.noSalesIcon}>
        <ReceiptText size={26} aria-hidden="true" />
      </span>
      <h2 className={styles.noSalesTitle}>
        {TAX_GAINS_COPY.noSalesTitle.replace("{year}", taxYear)}
      </h2>
      <p className={styles.noSalesBody}>{TAX_GAINS_COPY.noSalesBody}</p>
      {prevYear && (
        <button
          type="button"
          data-testid="mf-tg-prev-year"
          data-clickable=""
          data-effect="select"
          aria-pressed={false}
          className={styles.btnOutline}
          onClick={() => onYearChange(prevYear)}
        >
          {TAX_GAINS_COPY.previousYear.replace("{year}", prevYear)}
        </button>
      )}
    </div>
  );
}
