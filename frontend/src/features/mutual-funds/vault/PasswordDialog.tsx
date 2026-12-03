import { useId, useState } from "react";
import styles from "./vault.module.css";
import { vaultCardBCopy, vaultCardCCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { PasswordDialogProps } from "./vaultTypes";

export function PasswordDialog({
  data,
  error,
  onUnlock,
  onSkip,
}: PasswordDialogProps) {
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const passwordId = useId();
  const rememberId = useId();

  const detail = data.generic ? data.fund : formatTemplate(vaultCardCCopy.passwordDetail, {
    registrar: data.registrar,
    fund: data.fund,
    last4: data.folio_last4,
    member: data.member,
    time: data.arrived_time,
  });

  const rememberLabel = data.generic ? vaultCardBCopy.remember : formatTemplate(vaultCardCCopy.remember, {
    member: data.member,
    registrar: data.registrar,
  });

  const handleUnlock = async () => {
    if (!password.trim() || submitting) return;
    setSubmitting(true);
    try {
      await onUnlock(data.id, { password, remember });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={styles.dlgBackdrop}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-password-title"
        className={styles.dlg}
      >
        <div className={styles.dlgHeader}>
          <h2 id="mf-vault-password-title" className={styles.dlgTitle}>
            {vaultCardCCopy.passwordTitle}
          </h2>
          <p className={styles.dlgSub}>{detail}</p>
          {data.generic && <p className={styles.noteMuted}>{vaultCardBCopy.passwordHint}</p>}
        </div>

        {error && (
          <div role="alert" className={styles.errorBan}>
            {vaultCardBCopy.errors[error]}
          </div>
        )}

        <label className={styles.field} htmlFor={passwordId}>
          <span className={styles.fieldLabel}>{vaultCardCCopy.password}</span>
          <input
            id={passwordId}
            type="password"
            className={styles.inp}
            value={password}
            onChange={e => setPassword(e.target.value)}
          />
        </label>

        <div>
          <label className={styles.checkRow} htmlFor={rememberId}>
            <input
              id={rememberId}
              type="checkbox"
              checked={remember}
              onChange={e => setRemember(e.target.checked)}
            />
            <span>{rememberLabel}</span>
          </label>
          <div className={styles.noteMuted}>{vaultCardCCopy.passwordNote}</div>
        </div>

        <div className={styles.dlgFooter}>
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            onClick={onSkip}
          >
            {vaultCardCCopy.skip}
          </button>
          <button
            type="button"
            data-testid="mf-vault-unlock"
            data-clickable=""
            data-effect="open"
            className={styles.btn}
            disabled={!password.trim() || submitting}
            onClick={() => void handleUnlock()}
          >
            {vaultCardCCopy.unlock}
          </button>
        </div>
      </div>
    </div>
  );
}
