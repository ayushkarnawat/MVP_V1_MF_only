import styles from "./vault.module.css";
import { vaultCardCCopy, vaultCopy } from "./vaultCopy";
import type { HowStatementsReachYouProps } from "./vaultTypes";

export function HowStatementsReachYou({
  data, onClose,
  onRequest,
  onManageForwarding,
}: HowStatementsReachYouProps) {
  const requestsSummary =
    data.open_requests > 0
      ? `${data.open_requests} · ${data.registrar}`
      : vaultCopy.noneOpen;

  return (
    <section className={styles.cd} aria-labelledby="mf-vault-ways-title">
      <div className={styles.dlgHeader}>
        <h2 id="mf-vault-ways-title" className={styles.dlgTitle}>
          {vaultCardCCopy.waysTitle}
        </h2>
        <p className={styles.dlgSub}>{vaultCardCCopy.waysDetail}</p>
      </div>

      <div className={styles.wayList}>
        <div data-testid="mf-vault-way" className={styles.wayCard}>
          <div>
            <div className={styles.sourceTitle}>{vaultCardCCopy.upload}</div>
          </div>
          <span className={`${styles.chip} ${styles.chipPos}`}>{vaultCardCCopy.always}</span>
        </div>

        <div data-testid="mf-vault-way" className={styles.wayCard}>
          <div>
            <div className={styles.sourceTitle}>{vaultCardCCopy.requests}</div>
            <div className={styles.sourceSub}>{requestsSummary}</div>
          </div>
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            onClick={onRequest}
          >
            {vaultCardCCopy.newRequest}
          </button>
        </div>

        {data.forwarding_enabled && (
          <div data-testid="mf-vault-way" className={styles.wayCard}>
            <div>
              <div className={styles.sourceTitle}>{vaultCardCCopy.forwarding}</div>
            </div>
            <button
              type="button"
              data-clickable=""
              data-effect="open"
              className={styles.btnSecondary}
              onClick={onManageForwarding}
            >
              {vaultCardCCopy.manage}
            </button>
          </div>
        )}
      </div>
      {onClose && <button type="button" data-clickable="" data-effect="close" className={styles.btnSecondary} onClick={onClose}>{vaultCardCCopy.ok}</button>}
    </section>
  );
}
