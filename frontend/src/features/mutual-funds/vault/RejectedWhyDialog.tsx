import styles from "./vault.module.css";
import { vaultCardCCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { RejectedWhyDialogProps } from "./vaultTypes";

export function RejectedWhyDialog({ data, onClose }: RejectedWhyDialogProps) {
  const detail = formatTemplate(vaultCardCCopy.rejectedDetail, { date: data.date });

  return (
    <div className={styles.dlgBackdrop}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-rejected-title"
        className={styles.dlg}
      >
        <div className={styles.dlgHeader}>
          <h2 id="mf-vault-rejected-title" className={styles.dlgTitle}>
            {vaultCardCCopy.rejectedTitle}
          </h2>
          <p className={styles.dlgSub}>{detail}</p>
        </div>

        <div className={styles.metaTable}>
          <span className={styles.metaKey}>{vaultCardCCopy.from}</span>
          <span className={styles.metaVal}>{data.sender}</span>
          <span className={styles.metaKey}>{vaultCardCCopy.subject}</span>
          <span className={styles.metaVal}>{data.subject}</span>
          <span className={styles.metaKey}>{vaultCardCCopy.attachment}</span>
          <span className={styles.metaVal}>{data.attachment}</span>
        </div>

        <ul className={styles.whyList}>
          {vaultCardCCopy.checks.map((label, index) => {
            const passed = Boolean(data.checks[index]);
            return (
              <li
                key={label}
                data-testid="mf-vault-why-check"
                data-passed={String(passed)}
                className={styles.whyCheck}
              >
                <span className={`${styles.chip} ${passed ? styles.chipPos : styles.chipNeg}`}>
                  {passed ? "✓" : "✕"}
                </span>
                <span>{label}</span>
              </li>
            );
          })}
        </ul>

        <div className={styles.sourceSub}>{vaultCardCCopy.rejectedHelp}</div>

        <div className={styles.dlgFooter}>
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={styles.btn}
            onClick={onClose}
          >
            {vaultCardCCopy.ok}
          </button>
        </div>
      </div>
    </div>
  );
}
