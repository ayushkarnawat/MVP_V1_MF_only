import { useEffect, useRef, useState } from "react";
import { Download, Eye, MoreHorizontal } from "lucide-react";
import styles from "./vault.module.css";
import { vaultCardCCopy, vaultCopy } from "./vaultCopy";
import { capitalizeName, formatTemplate, memberAvatarColor, memberInitial } from "./vaultLogic";
import type { ByFolioTableProps, VaultFolio } from "./vaultTypes";

function statusChipClass(status: VaultFolio["status"]): string {
  switch (status) {
    case "have":
      return `${styles.chip} ${styles.chipPos}`;
    case "requested":
      return `${styles.chip} ${styles.chipWarn}`;
    case "missing":
      return `${styles.chip} ${styles.chipMuted}`;
  }
}

function FolioHaveActions({
  folio,
  onRequest,
  onDownload,
  onMove,
  onDelete,
}: {
  folio: VaultFolio;
  onRequest: (folioId: string) => void;
  onDownload?: (documentId: string) => void;
  onMove?: (documentId: string) => void;
  onDelete?: (ids: string[]) => void;
}) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const docId = folio.latest_document_id;

  useEffect(() => {
    if (!open) return;
    const handlePointerDown = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  const hasDocActions = Boolean(docId && (onDownload || onMove || onDelete));

  return (
    <div ref={containerRef} className={styles.rowActions}>
      <button
        type="button"
        data-testid="mf-vault-folio-request"
        data-clickable=""
        data-effect="open"
        className={`${styles.btnSecondary} ${styles.btnSm}`}
        onClick={() => onRequest(folio.id)}
      >
        <Eye size={14} aria-hidden="true" />
        {vaultCopy.view}
      </button>
      {docId && onDownload && (
        <button
          type="button"
          data-clickable=""
          data-effect="open"
          className={styles.iconBtn}
          aria-label={vaultCardCCopy.download}
          title={vaultCardCCopy.download}
          onClick={() => onDownload(docId)}
        >
          <Download size={16} aria-hidden="true" />
        </button>
      )}
      {hasDocActions && (
        <button
          type="button"
          data-clickable=""
          data-effect="open"
          className={styles.iconBtn}
          aria-label={vaultCopy.moreActions}
          aria-haspopup="menu"
          aria-expanded={open}
          onClick={() => setOpen(prev => !prev)}
        >
          <MoreHorizontal size={16} aria-hidden="true" />
        </button>
      )}
      {open && docId && hasDocActions && (
        <div role="menu" className={styles.menuPopover}>
          {onDownload && (
            <button
              type="button"
              role="menuitem"
              data-clickable=""
              data-effect="open"
              className={styles.menuItem}
              onClick={() => { setOpen(false); onDownload(docId); }}
            >
              {vaultCardCCopy.download}
            </button>
          )}
          {onMove && (
            <button
              type="button"
              role="menuitem"
              data-clickable=""
              data-effect="open"
              className={styles.menuItem}
              onClick={() => { setOpen(false); onMove(docId); }}
            >
              {vaultCardCCopy.move}
            </button>
          )}
          {onDelete && (
            <button
              type="button"
              role="menuitem"
              data-clickable=""
              data-effect="open"
              className={`${styles.menuItem} ${styles.menuItemDanger}`}
              onClick={() => { setOpen(false); onDelete([docId]); }}
            >
              {vaultCardCCopy.delete}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

export function ByFolioTable({ folios, counts, onRequest, onDownload, onMove, onDelete }: ByFolioTableProps) {
  return (
    <section className={styles.tableCard}>
      <div className={styles.filterBar} style={{ justifyContent: "space-between" }}>
        <div className={styles.sourceTitle}>{vaultCopy.byFolioTitle}</div>
        <div className={styles.actions}>
          <span className={`${styles.chip} ${styles.chipPos}`}>
            {formatTemplate(vaultCopy.have, { n: counts.have })}
          </span>
          <span className={`${styles.chip} ${styles.chipWarn}`}>
            {formatTemplate(vaultCopy.requested, { n: counts.requested })}
          </span>
          <span className={`${styles.chip} ${styles.chipMuted}`}>
            {formatTemplate(vaultCopy.missing, { n: counts.missing })}
          </span>
        </div>
      </div>

      <table className={styles.table}>
        <thead>
          <tr>
            {vaultCopy.folioColumns.map(col => (
              <th key={col}>{col}</th>
            ))}
            <th aria-label="Action" />
          </tr>
        </thead>
        <tbody>
          {folios.map(folio => {
            const memberName = capitalizeName(folio.member_label || folio.member_id);
            return (
              <tr key={folio.id} data-testid="mf-vault-folio-row">
                <td>
                  <span
                    className={styles.avSm}
                    style={{ background: memberAvatarColor(folio.member_id || memberName) }}
                    title={memberName}
                    aria-label={memberName}
                  >
                    {memberInitial(memberName)}
                  </span>
                </td>
                <td>
                  <span className={styles.cellBold}>{folio.fund}</span>{" "}
                  <span className={styles.cellMonoMuted}>{folio.folio_masked}</span>
                </td>
                <td>{folio.registrar}</td>
                <td>{folio.latest_soa ?? "—"}</td>
                <td>
                  <span data-testid="mf-vault-folio-status" className={statusChipClass(folio.status)}>
                    {folio.status_label}
                  </span>
                </td>
                <td>
                  {folio.status === "have" ? (
                    <FolioHaveActions
                      folio={folio}
                      onRequest={onRequest}
                      onDownload={onDownload}
                      onMove={onMove}
                      onDelete={onDelete}
                    />
                  ) : (
                    <button
                      type="button"
                      data-testid="mf-vault-folio-request"
                      data-clickable=""
                      data-effect="open"
                      className={`${styles.btnSecondary} ${styles.btnSm}`}
                      onClick={() => onRequest(folio.id)}
                    >
                      {vaultCopy.request}
                    </button>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}
