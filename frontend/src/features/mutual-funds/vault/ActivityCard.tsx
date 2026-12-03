import styles from "./vault.module.css";
import { vaultCopy } from "./vaultCopy";
import type { ActivityCardProps, VaultActivity } from "./vaultTypes";

function outcomeChipClass(outcome: VaultActivity["outcome"]): string {
  switch (outcome) {
    case "filed":
      return `${styles.chip} ${styles.chipPos}`;
    case "needs_password":
    case "needs_owner":
    case "cas_not_kept":
      return `${styles.chip} ${styles.chipWarn}`;
    case "rejected":
    case "storage_full":
      return `${styles.chip} ${styles.chipNeg}`;
    case "gmail_code":
      return `${styles.chip} ${styles.chipInfo}`;
  }
}

export function ActivityCard({ items, onAction }: ActivityCardProps) {
  return (
    <section className={styles.cd}>
      <div className={styles.sourceTitle}>{vaultCopy.activity}</div>
      <div className={styles.sourceSub}>{vaultCopy.activitySubtitle}</div>
      <div style={{ marginTop: 10 }}>
        {items.map(item => (
          <div
            key={item.id}
            data-testid="mf-vault-activity-row"
            data-outcome={item.outcome}
            className={styles.activityRow}
          >
            <div>
              <div className={styles.sourceTitle}>{item.detail}</div>
              <div className={styles.sourceSub}>
                {item.when} · {item.sender}
              </div>
            </div>
            {onAction && item.outcome !== "gmail_code" && item.outcome !== "storage_full" ? <button type="button" data-clickable="" data-effect="open" className={outcomeChipClass(item.outcome)} onClick={() => onAction(item.id)}>{item.label}</button> : <span className={outcomeChipClass(item.outcome)}>{item.label}</span>}
          </div>
        ))}
      </div>
    </section>
  );
}
