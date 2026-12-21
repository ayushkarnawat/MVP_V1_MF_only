import { useEffect, useState } from "react";
import styles from "./vault.module.css";
import { vaultForwardingCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { ForwardingSettingsDrawerProps, VaultInbox } from "./vaultTypes";

export function ForwardingSettingsDrawer({
  data,
  onUpdate,
  onRotate,
  onClose,
}: ForwardingSettingsDrawerProps) {
  const [inbox, setInbox] = useState<VaultInbox>(data);
  const [rotating, setRotating] = useState(false);

  useEffect(() => {
    setInbox(data);
  }, [data]);

  const copyAddress = () => {
    void navigator.clipboard?.writeText(inbox.address);
  };

  const handleToggleAccepting = () => {
    const next = !inbox.accepting;
    setInbox(prev => ({ ...prev, accepting: next }));
    void onUpdate({ accepting: next }).then(updated => {
      if (updated) setInbox(updated);
    });
  };

  const handleToggleNotify = () => {
    const next = !inbox.notify_attention;
    setInbox(prev => ({ ...prev, notify_attention: next }));
    void onUpdate({ notify_attention: next }).then(updated => {
      if (updated) setInbox(updated);
    });
  };

  const handleRotate = async () => {
    setRotating(true);
    try {
      const updated = await onRotate();
      setInbox(updated);
    } finally {
      setRotating(false);
    }
  };

  return (
    <div className={styles.drawerBackdrop}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-fwd-settings-title"
        className={styles.drawer}
      >
        <div className={styles.viewerHeader}>
          <div className={styles.dlgHeader}>
            <h2 id="mf-vault-fwd-settings-title" className={styles.dlgTitle}>
              {vaultForwardingCopy.settingsTitle}
            </h2>
          </div>
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={`${styles.btnSecondary} ${styles.btnSm}`}
            onClick={onClose}
          >
            {vaultForwardingCopy.close}
          </button>
        </div>

        <div className={styles.field}>
          <span className={styles.fieldLabel}>{vaultForwardingCopy.address}</span>
          <div className={styles.copyBox}>
            <span data-testid="mf-vault-fwd-address" className={styles.monoText}>
              {inbox.address}
            </span>
            <button
              type="button"
              data-clickable=""
              data-effect="open"
              className={`${styles.btnSecondary} ${styles.btnSm}`}
              onClick={copyAddress}
            >
              {vaultForwardingCopy.copy}
            </button>
          </div>
          {inbox.last_received && (
            <span className={styles.noteMuted}>
              {formatTemplate(vaultForwardingCopy.lastReceived, { when: inbox.last_received })}
            </span>
          )}
        </div>

        <div className={styles.rw}>
          <span className={styles.sourceTitle}>{vaultForwardingCopy.accepting}</span>
          <button
            type="button"
            role="switch"
            aria-checked={inbox.accepting}
            aria-label={vaultForwardingCopy.accepting}
            data-testid="mf-vault-fwd-accepting"
            data-clickable=""
            data-effect="switch"
            className={`${styles.sw} ${inbox.accepting ? styles.swOn : ""}`}
            onClick={handleToggleAccepting}
          >
            <span className={styles.swThumb} />
          </button>
        </div>

        <div className={styles.rw}>
          <span className={styles.sourceTitle}>{vaultForwardingCopy.notify}</span>
          <button
            type="button"
            role="switch"
            aria-checked={inbox.notify_attention}
            aria-label={vaultForwardingCopy.notify}
            data-clickable=""
            data-effect="switch"
            className={`${styles.sw} ${inbox.notify_attention ? styles.swOn : ""}`}
            onClick={handleToggleNotify}
          >
            <span className={styles.swThumb} />
          </button>
        </div>

        <div className={styles.rw}>
          <div>
            <div className={styles.sourceTitle}>{vaultForwardingCopy.changeAddress}</div>
            <div className={styles.sourceSub}>{vaultForwardingCopy.changeHelp}</div>
          </div>
          <button
            type="button"
            data-testid="mf-vault-fwd-change"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            disabled={rotating}
            onClick={() => void handleRotate()}
          >
            {vaultForwardingCopy.change}
          </button>
        </div>
      </div>
    </div>
  );
}
