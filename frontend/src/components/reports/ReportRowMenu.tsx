import { useEffect, useRef, useState } from "react";
import { Download, Eye, MoreHorizontal } from "lucide-react";
import { createReportAgain } from "../../lib/reports/reportsApi";
import type { ReportJob } from "../../lib/reports/reportsTypes";
import { REPORTS_COPY } from "./reportsCopy";
import styles from "./reports.module.css";

export interface ReportRowMenuProps {
  documentId: string;
  canCreateAgain?: boolean;
  onView?: () => void;
  onDownload: () => void;
  onRename: () => void;
  onDelete: () => void;
  onCreated?: (job: ReportJob) => void;
  onError?: () => void;
}

export function ReportRowMenu({
  documentId,
  canCreateAgain = true,
  onView,
  onDownload,
  onRename,
  onDelete,
  onCreated, onError,
}: ReportRowMenuProps) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const handlePointerDown = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  async function handleCreateAgain() {
    if (busy) return;
    setBusy(true);
    try {
      const job = await createReportAgain(documentId);
      setOpen(false);
      onCreated?.(job);
    } catch {
      onError?.();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div ref={containerRef} className={styles.rowActions}>
      {onView && (
        <button
          type="button"
          className={styles.iconBtn}
          aria-label="View"
          onClick={onView}
        >
          <Eye size={16} aria-hidden="true" />
        </button>
      )}
      <button
        type="button"
        className={styles.iconBtn}
        aria-label={REPORTS_COPY.download}
        onClick={onDownload}
      >
        <Download size={16} aria-hidden="true" />
      </button>
      <button
        type="button"
        data-testid="mf-rp-row-menu"
        className={styles.iconBtn}
        aria-label="More actions"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
      >
        <MoreHorizontal size={16} aria-hidden="true" />
      </button>

      {open && (
        <div role="menu" className={styles.menuPopover}>
          <button
            type="button"
            role="menuitem"
            className={styles.menuItem}
            onClick={() => {
              setOpen(false);
              onDownload();
            }}
          >
            {REPORTS_COPY.download}
          </button>
          <button
            type="button"
            role="menuitem"
            className={styles.menuItem}
            onClick={() => {
              setOpen(false);
              onRename();
            }}
          >
            {REPORTS_COPY.rename}
          </button>
          {canCreateAgain && (
            <button
              type="button"
              role="menuitem"
              className={styles.menuItem}
              disabled={busy}
              onClick={handleCreateAgain}
            >
              {REPORTS_COPY.createAgain}
            </button>
          )}
          <button
            type="button"
            role="menuitem"
            className={`${styles.menuItem} ${styles.menuItemDanger}`}
            onClick={() => {
              setOpen(false);
              onDelete();
            }}
          >
            {REPORTS_COPY.delete}
          </button>
        </div>
      )}
    </div>
  );
}
