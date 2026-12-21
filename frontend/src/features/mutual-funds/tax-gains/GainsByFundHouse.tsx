import { sumDecimalStrings } from "../../../lib/decimal";
import { formatRupees } from "../../../lib/format";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import type { GainsByFundHouseProps } from "./taxGainsTypes";
import styles from "./taxGains.module.css";

export function GainsByFundHouse({ rows }: GainsByFundHouseProps) {
  return (
    <div className={styles.card}>
      <h3 className={`${styles.h3} ${styles.amcTitle}`}>{TAX_GAINS_COPY.byAmc}</h3>

      {rows.map((row) => {
        const total = sumDecimalStrings([row.long_term, row.short_term]);
        return (
          <div key={row.amc} data-testid="mf-tg-amc-row" className={styles.amcRow}>
            <div className={styles.amcRowHead}>
              <b>{row.amc}</b>
              <span className={styles.num}>{formatRupees(total)}</span>
            </div>
            <div className={styles.bar}>
              <i
                data-testid="mf-tg-amc-bar-lt"
                className={styles.barLt}
                style={{ width: `${row.lt_pct}%` }}
              />
              <i
                data-testid="mf-tg-amc-bar-st"
                className={styles.barSt}
                style={{ width: `${row.st_pct}%` }}
              />
            </div>
          </div>
        );
      })}

      <div className={styles.legend}>
        <span className={styles.legendItem}>
          <span className={`${styles.dot} ${styles.dotLt}`} />
          {TAX_GAINS_COPY.longTerm}
        </span>
        <span className={styles.legendItem}>
          <span className={`${styles.dot} ${styles.dotSt}`} />
          {TAX_GAINS_COPY.shortTerm}
        </span>
      </div>
    </div>
  );
}
