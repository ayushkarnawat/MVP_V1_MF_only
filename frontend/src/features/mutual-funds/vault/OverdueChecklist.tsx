import styles from "./vault.module.css";
import { vaultCardCCopy, vaultCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { OverdueChecklistProps } from "./vaultTypes";

export function OverdueChecklist({
  data,
  onCancel,
  onUpload,
  onRequestAgain,
}: OverdueChecklistProps) {
  const title = formatTemplate(vaultCardCCopy.overdueTitle, { registrar: data.registrar });
  const detail = formatTemplate(vaultCardCCopy.overdueDetail, {
    ago: data.ago,
    folios: data.folios,
  });

  return (
    <section className={styles.cd} aria-labelledby="mf-vault-overdue-title">
      <div className={styles.dlgHeader}>
        <h2 id="mf-vault-overdue-title" className={styles.dlgTitle}>
          {title}
        </h2>
        <p className={styles.dlgSub}>{detail}</p>
      </div>

      <div className={styles.sectionLabel}>{vaultCardCCopy.checkTitle}</div>

      <div className={styles.wayList}>
        <div className={styles.checkItem}>
          <div className={styles.checkTitle}>{vaultCardCCopy.spam}</div>
          <div className={styles.checkDetail}>{vaultCardCCopy.spamDetail}</div>
        </div>

        <div className={styles.checkItem}>
          <div className={styles.checkTitle}>{vaultCardCCopy.whoseEmail}</div>
          <div className={styles.checkDetail}>{vaultCardCCopy.whoseEmailDetail}</div>
          {data.forwarding_enabled && (
            <div className={styles.checkDetail}>{vaultCardCCopy.forwardFromMember}</div>
          )}
        </div>

        <div className={styles.checkItem}>
          <div className={styles.checkTitle}>{vaultCardCCopy.typed}</div>
          <div className={styles.checkDetail}>{vaultCardCCopy.typedDetail}</div>
        </div>

        <div className={styles.checkItem}>
          <div className={styles.checkTitle}>{vaultCardCCopy.timing}</div>
          <div className={styles.checkDetail}>{vaultCardCCopy.timingDetail}</div>
        </div>
      </div>

      <div className={styles.noteMuted}>{vaultCardCCopy.closes}</div>

      <div className={styles.dlgFooter}>
        <button
          type="button"
          data-clickable=""
          data-effect="open"
          className={styles.btnSecondary}
          onClick={onCancel}
        >
          {vaultCopy.cancelRequest}
        </button>
        <button
          type="button"
          data-clickable=""
          data-effect="open"
          className={styles.btnSecondary}
          onClick={onUpload}
        >
          {vaultCardCCopy.uploadNow}
        </button>
        <button
          type="button"
          data-clickable=""
          data-effect="open"
          className={styles.btn}
          onClick={onRequestAgain}
        >
          {vaultCopy.requestAgain}
        </button>
      </div>
    </section>
  );
}
