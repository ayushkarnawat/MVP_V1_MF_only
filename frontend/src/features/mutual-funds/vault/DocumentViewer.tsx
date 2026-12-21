import { useEffect, useState } from "react";
import styles from "./vault.module.css";
import { vaultCardBCopy, vaultCardCCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { DocumentViewerProps } from "./vaultTypes";

export function DocumentViewer({
  data,
  open,
  getFile,
  onDownload,
  onMove,
  onDelete,
  onClose,
}: DocumentViewerProps) {
  const [objectUrl, setObjectUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      setObjectUrl(null);
      return;
    }

    let cancelled = false;
    let createdUrl: string | null = null;

    void getFile(data.document.id).then(blob => {
      if (cancelled) return;
      createdUrl = URL.createObjectURL(blob);
      setObjectUrl(createdUrl);
    });

    return () => {
      cancelled = true;
      if (createdUrl) {
        URL.revokeObjectURL(createdUrl);
      }
      setObjectUrl(null);
    };
  }, [open, data.document.id, getFile]);

  if (!open) {
    return null;
  }

  const caption = data.document.how_it_came !== "Forwarded" ? [data.member, data.document.issuer, data.period, data.date].filter(Boolean).join(" · ") : formatTemplate(vaultCardCCopy.viewerCaption, {
    member: data.member,
    registrar: data.document.issuer,
    period: data.period,
    date: data.date,
  });

  const footer = data.pages <= 0 ? `${data.size_label} · stored encrypted` : formatTemplate(vaultCardCCopy.viewerFooter, {
    page: data.page,
    pages: data.pages,
    size: data.size_label,
  });

  return (
    <div className={styles.drawerBackdrop}>
      <div
        data-testid="mf-vault-viewer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-viewer-title"
        className={`${styles.drawer} ${styles.viewerDrawer}`}
      >
        <div className={styles.viewerHeader}>
          <div className={styles.dlgHeader}>
            <h2 id="mf-vault-viewer-title" className={styles.dlgTitle}>
              {data.document.title}
            </h2>
            <p className={styles.dlgSub}>{caption}</p>
          </div>
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={`${styles.btnSecondary} ${styles.btnSm}`}
            onClick={onClose}
          >
            {vaultCardBCopy.close}
          </button>
        </div>

        <div className={styles.viewerActions}>
          <button
            type="button"
            data-testid="mf-vault-download"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            onClick={() => onDownload(data.document.id)}
          >
            {vaultCardCCopy.download}
          </button>
          <button
            type="button"
            data-testid="mf-vault-move"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            onClick={() => onMove(data.document.id)}
          >
            {vaultCardCCopy.move}
          </button>
          <button
            type="button"
            data-testid="mf-vault-delete"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            onClick={() => onDelete(data.document.id)}
          >
            {vaultCardCCopy.delete}
          </button>
        </div>

        <div data-testid="mf-vault-viewer-frame" className={styles.viewerFrame}>
          {objectUrl &&
            (data.mime === "application/pdf" ? (
              <object
                data={objectUrl}
                type="application/pdf"
                aria-label={data.filename}
                className={styles.viewerMedia}
              />
            ) : (
              <img
                src={objectUrl}
                alt={data.filename}
                className={styles.viewerMedia}
              />
            ))}
        </div>

        <div className={styles.viewerFooter}>
          <span>{footer}</span>
        </div>
      </div>
    </div>
  );
}
