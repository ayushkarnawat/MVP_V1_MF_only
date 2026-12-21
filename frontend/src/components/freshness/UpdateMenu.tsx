import { useEffect, useRef } from "react";
import { FileText, Link2 } from "lucide-react";
import { formatDayMonth } from "@/lib/freshness/format";
import { FR } from "@/lib/freshness/freshnessCopy";
import type { FreshnessRow, Route } from "@/lib/freshness/types";
import styles from "./freshness.module.css";

export interface UpdateMenuProps {
  row: FreshnessRow;
  onUpload: (memberId: string) => void;
  onFetch: (memberId: string) => void;
  onClose: () => void;
}

function firstName(row: FreshnessRow): string {
  return row.name.trim().split(/\s+/)[0];
}

export function UpdateMenu({ row, onUpload, onFetch, onClose }: UpdateMenuProps) {
  const menuRef = useRef<HTMLDivElement>(null);
  const uploadOnly =
    row.routes.length === 1 && row.routes[0] === "upload_cas" && row.note !== "wait_until";

  useEffect(() => {
    if (uploadOnly) {
      onUpload(row.member_id);
      return;
    }
    menuRef.current?.focus();
  }, [uploadOnly, onUpload, row.member_id]);

  if (uploadOnly) {
    return null;
  }

  const name = firstName(row);
  const title = FR.menuTitle(name);
  const preferred: Route = row.last_route ?? row.routes[0] ?? "upload_cas";
  const hasMfc = row.routes.includes("fetch_mfcentral") && row.note !== "wait_until";
  const orderedRoutes: Route[] = row.routes.length
    ? row.routes.filter((r): r is Route => r === "upload_cas" || (r === "fetch_mfcentral" && hasMfc))
    : ["upload_cas"];

  if (!orderedRoutes.includes("upload_cas")) {
    orderedRoutes.push("upload_cas");
  }

  const waitNoteText =
    row.note === "wait_until" && row.wait_until
      ? FR.waitLine(formatDayMonth(row.wait_until))
      : row.note === "paused"
        ? FR.paused
        : null;

  return (
    <div
      ref={menuRef}
      role="menu"
      aria-label={title}
      data-testid="mf-fr-menu"
      tabIndex={-1}
      className={styles.menu}
      onKeyDown={(e) => {
        if (e.key === "Escape") {
          e.stopPropagation();
          onClose();
        }
      }}
    >
      <div className={styles.menuTitle}>{title}</div>

      {orderedRoutes.map((route) => {
        if (route === "upload_cas") {
          const isPreferred = preferred === "upload_cas";
          const sub = row.last_date ? FR.menuUploadSub(name, formatDayMonth(row.last_date)) : null;
          return (
            <button
              key="upload_cas"
              type="button"
              role="menuitem"
              data-testid="mf-fr-menu-upload"
              data-clickable="true"
              data-effect="upload-cas"
              data-preferred={isPreferred ? "true" : undefined}
              className={styles.menuItem}
              onClick={() => onUpload(row.member_id)}
            >
              <span className={`${styles.tileIc} ${styles.tileIcUpload}`}>
                <FileText size={16} aria-hidden="true" />
              </span>
              <span className={styles.menuItemBody}>
                <div className={`${styles.sm} ${styles.b6}`}>{FR.menuUpload}</div>
                {sub && <div className={`${styles.xs} ${styles.mu}`}>{sub}</div>}
              </span>
            </button>
          );
        }

        const isPreferred = preferred === "fetch_mfcentral";
        return (
          <button
            key="fetch_mfcentral"
            type="button"
            role="menuitem"
            data-testid="mf-fr-menu-mfc"
            data-clickable="true"
            data-effect="fetch-mfcentral"
            data-preferred={isPreferred ? "true" : undefined}
            className={styles.menuItem}
            onClick={() => onFetch(row.member_id)}
          >
            <span className={`${styles.tileIc} ${styles.tileIcMfc}`}>
              <Link2 size={16} aria-hidden="true" />
            </span>
            <span className={styles.menuItemBody}>
              <div className={`${styles.sm} ${styles.b6}`}>{FR.menuFetch}</div>
              <div className={`${styles.xs} ${styles.mu}`}>{FR.menuFetchSub}</div>
            </span>
          </button>
        );
      })}

      {waitNoteText && <div className={styles.menuNote}>{waitNoteText}</div>}
    </div>
  );
}
