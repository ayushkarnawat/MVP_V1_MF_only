import { useState } from "react";
import styles from "./vault.module.css";
import { vaultCardBCopy, vaultCardCCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { DeleteDialogProps } from "./vaultTypes";

export function DeleteDialog({ data, onDelete, onClose }: DeleteDialogProps) {
  const [submitting, setSubmitting] = useState(false);
  const isSingle = data.documents.length === 1;
  const first = data.documents[0];

  const title = isSingle
    ? vaultCardCCopy.deleteTitle
    : formatTemplate(vaultCardCCopy.deleteManyTitle, { n: data.documents.length });

  const detail =
    isSingle && first
      ? formatTemplate(vaultCardCCopy.deleteDetail, {
          document: first.label,
          registrar: first.registrar,
        })
      : vaultCardCCopy.deleteManyDetail;

  const handleConfirm = async () => {
    if (submitting || data.documents.length === 0) return;
    setSubmitting(true);
    try {
      await onDelete(data.documents.map(doc => doc.id));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={styles.dlgBackdrop}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-delete-title"
        className={styles.dlg}
      >
        <div className={styles.dlgHeader}>
          <h2 id="mf-vault-delete-title" className={styles.dlgTitle}>
            {title}
          </h2>
          <p className={styles.dlgSub}>{detail}</p>
        </div>

        {!isSingle && (
          <ul className={styles.consentList}>
            {data.documents.map(doc => (
              <li key={doc.id}>{doc.label}</li>
            ))}
          </ul>
        )}

        <div className={styles.noteMuted}>{vaultCardCCopy.irreversible}</div>

        <div className={styles.dlgFooter}>
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            onClick={onClose}
          >
            {vaultCardBCopy.cancel}
          </button>
          <button
            type="button"
            data-testid="mf-vault-delete-confirm"
            data-clickable=""
            data-effect="open"
            className={styles.btnDanger}
            disabled={submitting || data.documents.length === 0}
            onClick={() => void handleConfirm()}
          >
            {vaultCardCCopy.deletePermanently}
          </button>
        </div>
      </div>
    </div>
  );
}
