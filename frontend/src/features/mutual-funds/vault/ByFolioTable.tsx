import styles from "./vault.module.css";
import { vaultCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { ByFolioTableProps, VaultFolio } from "./vaultTypes";

function statusChipClass(status: VaultFolio["status"]): string {
  switch (status) {
    case "have":
      return `${styles.chip} ${styles.chipPos}`;
    case "requested":
      return `${styles.chip} ${styles.chipWarn}`;
    case "missing":
      return `${styles.chip} ${styles.chipMuted}`;
  }
}

export function ByFolioTable({ folios, counts, onRequest }: ByFolioTableProps) {
  return (
    <section className={styles.tableCard}>
      <div className={styles.filterBar} style={{ justifyContent: "space-between" }}>
        <div className={styles.sourceTitle}>{vaultCopy.byFolioTitle}</div>
        <div className={styles.actions}>
          <span className={`${styles.chip} ${styles.chipPos}`}>
            {formatTemplate(vaultCopy.have, { n: counts.have })}
          </span>
          <span className={`${styles.chip} ${styles.chipWarn}`}>
            {formatTemplate(vaultCopy.requested, { n: counts.requested })}
          </span>
          <span className={`${styles.chip} ${styles.chipMuted}`}>
            {formatTemplate(vaultCopy.missing, { n: counts.missing })}
          </span>
        </div>
      </div>

      <table className={styles.table}>
        <thead>
          <tr>
            {vaultCopy.folioColumns.map(col => (
              <th key={col}>{col}</th>
            ))}
            <th aria-label="Action" />
          </tr>
        </thead>
        <tbody>
          {folios.map(folio => (
            <tr key={folio.id} data-testid="mf-vault-folio-row">
              <td>{folio.member_label ?? folio.member_id}</td>
              <td>
                {folio.fund} {folio.folio_masked}
              </td>
              <td>{folio.registrar}</td>
              <td>{folio.latest_soa ?? "—"}</td>
              <td>
                <span data-testid="mf-vault-folio-status" className={statusChipClass(folio.status)}>
                  {folio.status_label}
                </span>
              </td>
              <td>
                <button
                  type="button"
                  data-testid="mf-vault-folio-request"
                  data-clickable=""
                  data-effect="open"
                  className={`${styles.btnSecondary} ${styles.btnSm}`}
                  onClick={() => onRequest(folio.id)}
                >
                  {folio.status === "have" ? vaultCopy.view : vaultCopy.request}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
