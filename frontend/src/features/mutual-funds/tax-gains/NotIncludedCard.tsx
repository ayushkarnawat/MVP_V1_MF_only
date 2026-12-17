import { formatRupees } from "../../../lib/format";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import type { NotIncludedCardProps } from "./taxGainsTypes";
import styles from "./taxGains.module.css";

// Tax D4: the sales and holdings left out of the totals, one row per member, fund and reason.
export function NotIncludedCard({ data }: NotIncludedCardProps) {
  const items = data.not_included ?? [];
  if (items.length === 0) return null;
  return (
    <section data-testid="mf-tg-not-included" className={`${styles.card} ${styles.notIncludedCard}`}>
      <h3 className={styles.h3}>{TAX_GAINS_COPY.notIncludedTitle}</h3>
      <p className={styles.tileSub}>{TAX_GAINS_COPY.notIncludedBody}</p>
      {items.map((item) => (
        <div
          key={`${item.member_id}-${item.scheme_id}-${item.kind}-${item.reason}`}
          data-testid="mf-tg-not-included-row"
          className={styles.notIncludedRow}
        >
          <span>
            <b>{item.fund}</b>
            <span className={styles.tileSub}>
              {" "}
              · {item.member_name} ·{" "}
              {item.kind === "sold" ? TAX_GAINS_COPY.notIncludedSold : TAX_GAINS_COPY.notIncludedHeld}
            </span>
          </span>
          <span>{item.text}</span>
          <span className={styles.num}>{item.value === null ? "" : formatRupees(item.value)}</span>
        </div>
      ))}
    </section>
  );
}
