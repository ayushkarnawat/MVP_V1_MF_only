import styles from "./vault.module.css";
import { vaultCardBCopy, vaultCopy } from "./vaultCopy";
import type { MakeAutomaticDialogProps } from "./vaultTypes";

export function MakeAutomaticDialog({
  forwarding_enabled,
  onSetUp,
  onClose,
}: MakeAutomaticDialogProps) {
  return (
    <div className={styles.dlgBackdrop}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-automatic-title"
        className={styles.dlg}
      >
        <div className={styles.dlgHeader}>
          <h2 id="mf-vault-automatic-title" className={styles.dlgTitle}>
            {vaultCardBCopy.automaticTitle}
          </h2>
          <p className={styles.dlgSub}>{vaultCardBCopy.automaticSubtitle}</p>
        </div>

        {forwarding_enabled ? (
          <div className={styles.fileCard}>
            <div className={styles.fileCardHeader}>
              <div className={styles.sourceTitle}>{vaultCopy.forwarding}</div>
              <span className={`${styles.chip} ${styles.chipPos}`}>{vaultCardBCopy.provider}</span>
            </div>
            <div className={styles.sourceSub}>{vaultCardBCopy.automaticDetail}</div>
            <div>
              <span className={`${styles.chip} ${styles.chipMuted}`}>{vaultCardBCopy.newOnly}</span>
            </div>
          </div>
        ) : (
          <div className={styles.sourceSub}>{vaultCardBCopy.later}</div>
        )}

        <div className={styles.dlgFooter}>
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            onClick={onClose}
          >
            {vaultCopy.notNow}
          </button>
          {forwarding_enabled && (
            <button
              type="button"
              data-clickable=""
              data-effect="open"
              className={styles.btn}
              onClick={onSetUp}
            >
              {vaultCopy.setUp}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
