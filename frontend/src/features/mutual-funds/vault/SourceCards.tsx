import styles from "./vault.module.css";
import { vaultCopy } from "./vaultCopy";
import type { SourceCardsProps } from "./vaultTypes";

export function SourceCards({ data }: SourceCardsProps) {
  const requestChipClass =
    data.request?.state === "overdue"
      ? `${styles.chip} ${styles.chipWarn}`
      : data.request?.state === "arrived"
        ? `${styles.chip} ${styles.chipPos}`
        : data.request
          ? `${styles.chip} ${styles.chipInfo}`
          : `${styles.chip} ${styles.chipMuted}`;

  const requestStatus = data.request
    ? data.request.state === "overdue"
      ? vaultCopy.overdue
      : data.request.title
    : vaultCopy.noneOpen;

  return (
    <div className={styles.sourceGrid}>
      {data.forwarding_enabled && (
        <div data-testid="mf-vault-source-card" className={styles.sourceCard}>
          <div>
            <div className={styles.sourceTitle}>{vaultCopy.forwarding}</div>
            <div className={styles.sourceSub}>{vaultCopy.activitySubtitle}</div>
          </div>
          <span className={`${styles.chip} ${styles.chipPos}`}>{vaultCopy.on}</span>
        </div>
      )}
      <div data-testid="mf-vault-source-card" className={styles.sourceCard}>
        <div>
          <div className={styles.sourceTitle}>{vaultCopy.requests}</div>
          <div className={styles.sourceSub}>
            {data.request ? data.request.detail : vaultCopy.noneOpen}
          </div>
        </div>
        <span className={requestChipClass}>{requestStatus}</span>
      </div>
    </div>
  );
}
