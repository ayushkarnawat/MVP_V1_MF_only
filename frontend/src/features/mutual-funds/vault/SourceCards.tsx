import styles from "./vault.module.css";
import { vaultCopy } from "./vaultCopy";
import type { SourceCardsProps } from "./vaultTypes";

export function SourceCards({ data, accepting = true, forwardingAddress, onForwarding, onRequests }: SourceCardsProps) {
  const requestChipClass =
    data.request?.state === "overdue"
      ? `${styles.chip} ${styles.chipWarn}`
      : data.request?.state === "arrived"
        ? `${styles.chip} ${styles.chipPos}`
        : data.request
          ? `${styles.chip} ${styles.chipWarn}`
          : `${styles.chip} ${styles.chipPos}`;

  const requestStatus = data.request
    ? data.request.state === "overdue"
      ? vaultCopy.overdue
      : data.request.title
    : vaultCopy.done;

  return (
    <div className={styles.sourceGrid}>
      {data.forwarding_enabled && (
        <div data-testid="mf-vault-source-card" className={styles.sourceCard}>
          <span className={styles.tileIc} aria-hidden="true">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M15 5l6 6-6 6" />
              <path d="M21 11H9a6 6 0 0 0-6 6v2" />
            </svg>
          </span>
          <div className={styles.sourceCardBody}>
            <div className={styles.sourceCardTop}>
              <div className={styles.sourceTitle}>{vaultCopy.forwarding}</div>
              <span className={`${styles.chip} ${styles.chipPos}`}>{accepting ? vaultCopy.on : vaultCopy.off}</span>
            </div>
            <div className={styles.sourceSub}>{forwardingAddress || vaultCopy.activitySubtitle}</div>
          </div>
          {onForwarding && (
            <div className={styles.sourceCardActions}>
              <button type="button" data-clickable="" data-effect="open" className={`${styles.btnSecondary} ${styles.btnSm}`} onClick={onForwarding}>
                {accepting ? vaultCopy.change : vaultCopy.setUp}
              </button>
            </div>
          )}
        </div>
      )}
      <div data-testid="mf-vault-source-card" className={styles.sourceCard}>
        <span className={styles.tileIc} aria-hidden="true">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M14 3H6v18h12V7z" />
            <path d="M14 3v4h4" />
          </svg>
        </span>
        <div className={styles.sourceCardBody}>
          <div className={styles.sourceCardTop}>
            <div className={styles.sourceTitle}>{vaultCopy.requests}</div>
            <span className={requestChipClass}>{requestStatus}</span>
          </div>
          <div className={styles.sourceSub}>
            {data.request ? data.request.detail : vaultCopy.noneOpen}
          </div>
        </div>
        {onRequests && (
          <div className={styles.sourceCardActions}>
            <button type="button" data-clickable="" data-effect="open" className={`${styles.btnSecondary} ${styles.btnSm}`} onClick={onRequests}>
              {vaultCopy.view}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
