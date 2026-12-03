import { formatDate, formatRupees } from "../../../lib/format";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import { formatSignedRupees, formatUnits } from "./taxGainsFormat";
import type { LotLine, LotsTableProps } from "./taxGainsTypes";
import styles from "./taxGains.module.css";

function TermChip({ lot }: { lot: LotLine }) {
  if (lot.term === "unknown") {
    return (
      <span className={`${styles.chip} ${styles.chipWarn}`}>
        {TAX_GAINS_COPY.needsDate}
      </span>
    );
  }
  if (lot.term === "long") {
    return (
      <span className={`${styles.chip} ${styles.chipInfo}`}>
        {lot.grandfathered ? TAX_GAINS_COPY.grandfathered : TAX_GAINS_COPY.ltChip}
      </span>
    );
  }
  return (
    <span className={`${styles.chip} ${styles.chipMuted}`}>
      {TAX_GAINS_COPY.stChip}
    </span>
  );
}

const REALISED_RIGHT_ALIGNED = new Set(["Units", "Cost", "Sale value", "Gain"]);
const UNREALISED_RIGHT_ALIGNED = new Set(["Units", "Cost", "Value", "Gain"]);

export function LotsTable({ parts, view, onViewChange }: LotsTableProps) {
  const rows =
    view === "realised"
      ? [...parts.flatMap((part) => part.realised), ...parts.flatMap((part) => part.unknown)]
      : parts.flatMap((part) => part.unrealised);

  const headers =
    view === "realised" ? TAX_GAINS_COPY.headers : TAX_GAINS_COPY.unrealisedHeaders;
  const rightAligned =
    view === "realised" ? REALISED_RIGHT_ALIGNED : UNREALISED_RIGHT_ALIGNED;

  return (
    <div data-testid="mf-tg-lots" className={`${styles.card} ${styles.lotsCard}`}>
      <div className={styles.lotsHeader}>
        <h3 className={styles.h3}>{TAX_GAINS_COPY.lots}</h3>
        <div data-testid="mf-tg-lots-view" className={styles.seg}>
          <button
            type="button"
            data-clickable=""
            data-effect="switch"
            aria-pressed={view === "realised"}
            className={`${styles.segBtn} ${view === "realised" ? styles.segBtnActive : ""}`}
            onClick={() => onViewChange("realised")}
          >
            {TAX_GAINS_COPY.realised}
          </button>
          <button
            type="button"
            data-clickable=""
            data-effect="switch"
            aria-pressed={view === "unrealised"}
            className={`${styles.segBtn} ${view === "unrealised" ? styles.segBtnActive : ""}`}
            onClick={() => onViewChange("unrealised")}
          >
            {TAX_GAINS_COPY.unrealisedView}
          </button>
        </div>
      </div>

      <table className={styles.table}>
        <thead>
          <tr>
            {headers.map((header) => (
              <th key={header} className={rightAligned.has(header) ? styles.r : undefined}>
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((lot) => {
            const gain = formatSignedRupees(lot.gain);
            const gainClass =
              gain.sign === "pos"
                ? `${styles.r} ${styles.pos}`
                : gain.sign === "neg"
                  ? `${styles.r} ${styles.neg}`
                  : styles.r;

            return (
              <tr key={lot.id} data-testid="mf-tg-lot-row">
                <td className={styles.b6}>{lot.fund}</td>
                <td>
                  {lot.bought ? (
                    formatDate(lot.bought)
                  ) : (
                    <span className={styles.unknown}>{TAX_GAINS_COPY.unknown}</span>
                  )}
                </td>
                {view === "realised" && <td>{formatDate(lot.sold)}</td>}
                <td className={styles.r}>{formatUnits(lot.units)}</td>
                <td className={styles.r}>
                  {lot.cost !== null ? (
                    formatRupees(lot.cost)
                  ) : (
                    <span className={styles.unknown}>{TAX_GAINS_COPY.unknown}</span>
                  )}
                </td>
                <td className={styles.r}>{formatRupees(lot.value)}</td>
                <td>
                  <TermChip lot={lot} />
                </td>
                <td className={gainClass}>
                  {lot.gain === null ? (
                    <span title="Purchase date or cost is unknown">—</span>
                  ) : (
                    gain.text
                  )}
                </td>
                {view === "unrealised" && (
                  <td>{lot.long_term_on ? formatDate(lot.long_term_on) : "—"}</td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
