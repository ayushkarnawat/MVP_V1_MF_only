import { formatRupees } from "../../../lib/format";
import { navPriceLabel } from "../whatif/whatIfCopy";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import { formatBareRupees, formatRatePercent } from "./taxGainsFormat";
import type { TaxTilesProps } from "./taxGainsTypes";
import styles from "./taxGains.module.css";

export function TaxTiles({ data }: TaxTilesProps) {
  const { tiles, has_sales } = data;
  const surchargeNotice = data.parts.map((part) => part.estimate.surcharge_notice).find(Boolean);
  const navLabel = navPriceLabel(data.nav_date);

  const stSub = has_sales
    ? TAX_GAINS_COPY.equitySt.replace("{rate}", formatRatePercent(tiles.stcg_rate))
    : TAX_GAINS_COPY.nothingSold;

  const ltSub = has_sales
    ? tiles.lt_exempt !== null && tiles.lt_taxable !== null
      ? TAX_GAINS_COPY.exemption
          .replace("{exempt}", formatBareRupees(tiles.lt_exempt))
          .replace("{taxable}", formatBareRupees(tiles.lt_taxable))
      : null
    : TAX_GAINS_COPY.unusedExemption.replace("{amount}", formatBareRupees(tiles.exemption));

  const taxSub = has_sales
    ? TAX_GAINS_COPY.cessIncluded.replace("{rate}", formatRatePercent(tiles.cess_rate))
    : TAX_GAINS_COPY.noSales;

  const unrealisedSub =
    tiles.unrealised_lt !== null && tiles.unrealised_st !== null
      ? TAX_GAINS_COPY.unrealisedSplit
          .replace("{lt}", formatBareRupees(tiles.unrealised_lt))
          .replace("{st}", formatBareRupees(tiles.unrealised_st))
      : null;

  return (
    <div className={styles.tilesGrid}>
      {tiles.realised_st !== null && (
        <div data-testid="mf-tg-tile-st" className={`${styles.card} ${styles.tileCard}`}>
          <div className={styles.eyebrow}>{TAX_GAINS_COPY.st}</div>
          <div className={styles.tileValue}>{formatRupees(tiles.realised_st)}</div>
          <div className={styles.tileSub}>{stSub}</div>
        </div>
      )}

      {tiles.realised_lt !== null && (
        <div data-testid="mf-tg-tile-lt" className={`${styles.card} ${styles.tileCard}`}>
          <div className={styles.eyebrow}>{TAX_GAINS_COPY.lt}</div>
          <div className={styles.tileValue}>{formatRupees(tiles.realised_lt)}</div>
          {ltSub && <div className={styles.tileSub}>{ltSub}</div>}
        </div>
      )}

      {tiles.estimated_tax !== null && (
        <div data-testid="mf-tg-tile-tax" className={`${styles.card} ${styles.tileCard}`}>
          <div className={styles.eyebrow}>{TAX_GAINS_COPY.tax}</div>
          <div className={styles.tileValue}>{formatRupees(tiles.estimated_tax)}</div>
          <div className={styles.tileSub}>{taxSub}</div>
          {surchargeNotice && (
            <div data-testid="mf-tg-surcharge-notice" className={styles.tileSub}>
              {surchargeNotice}
            </div>
          )}
        </div>
      )}

      {tiles.unrealised !== null && (
        <div data-testid="mf-tg-tile-unrealised" className={`${styles.card} ${styles.tileCard}`}>
          <div className={styles.eyebrow}>{TAX_GAINS_COPY.unrealised}</div>
          <div className={styles.tileValue}>{formatRupees(tiles.unrealised)}</div>
          {unrealisedSub && <div className={styles.tileSub}>{unrealisedSub}</div>}
          {navLabel && (
            <div data-testid="mf-tg-nav-date" className={styles.tileSub}>
              {navLabel}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
