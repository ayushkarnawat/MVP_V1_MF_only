import { useEffect, useId, useRef } from "react";
import type { KeyboardEvent } from "react";
import { X } from "lucide-react";
import { folioHealthCopy as copy } from "./folioHealthCopy";
import styles from "./folioHealth.module.css";

interface WhatWeCheckDialogProps {
  onClose: () => void;
}

const FOCUSABLE_SELECTOR = 'button, [href], input, select, textarea, [tabindex="0"]';

export function WhatWeCheckDialog({ onClose }: WhatWeCheckDialogProps) {
  const titleId = useId();
  const dialogRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    const focusable = dialog.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR);
    if (focusable.length > 0) {
      focusable[0].focus();
    } else {
      dialog.focus();
    }
  }, []);

  const handleKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose();
      return;
    }
    if (event.key === "Tab" && dialogRef.current) {
      const focusable = Array.from(dialogRef.current.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR));
      if (focusable.length === 0) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
  };

  return (
    <div className={styles.ov} onClick={onClose}>
      <div
        ref={dialogRef}
        data-testid="mf-fh-check-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        className={styles.checkDlg}
        onClick={event => event.stopPropagation()}
        onKeyDown={handleKeyDown}
      >
        <div className={styles.dlgHead}>
          <div>
            <h2 id={titleId} className={styles.h2}>{copy.checkTitle}</h2>
            <div className={styles.checkSub}>{copy.checkSub}</div>
          </div>
          <button
            type="button"
            data-clickable
            data-effect="close-what-we-check"
            aria-label={copy.close}
            className={styles.xBtn}
            onClick={onClose}
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        <table className={styles.table}>
          <thead>
            <tr>
              {copy.checkHeads.map(head => (
                <th key={head} scope="col">{head}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {copy.checkRows.map(([label, ...cells]) => (
              <tr key={label}>
                <td className={styles.b6}>{label}</td>
                {cells.map((cell, idx) => (
                  <td key={idx} className={cell === copy.none || cell === "No" ? styles.mu : undefined}>
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>

        <div className={styles.dlgFoot}>
          <button
            type="button"
            data-testid="mf-fh-check-got-it"
            data-clickable
            data-effect="close-what-we-check"
            className={styles.btnPrimary}
            onClick={onClose}
          >
            {copy.gotIt}
          </button>
        </div>
      </div>
    </div>
  );
}
