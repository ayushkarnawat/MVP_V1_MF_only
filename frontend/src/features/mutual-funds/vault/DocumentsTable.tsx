import { useEffect, useMemo, useRef, useState } from "react";
import { Download, Eye, MoreHorizontal } from "lucide-react";
import styles from "./vault.module.css";
import { vaultCardCCopy, vaultCopy } from "./vaultCopy";
import { capitalizeName, filterDocuments, kindLabel, memberAvatarColor, memberInitial } from "./vaultLogic";
import type { DocumentsTableProps, VaultDocument, VaultKind } from "./vaultTypes";

function kindChipClass(kind: VaultKind): string {
  switch (kind) {
    case "report":
      return `${styles.chip} ${styles.chipPos}`;
    case "soa":
    case "gains":
      return `${styles.chip} ${styles.chipInfo}`;
    default:
      return `${styles.chip} ${styles.chipMuted}`;
  }
}

function DocumentRowActions({
  doc,
  onView,
  onDownload,
  onMove,
  onDelete,
}: {
  doc: VaultDocument;
  onView?: (id: string) => void;
  onDownload?: (id: string) => void;
  onMove?: (id: string) => void;
  onDelete?: (ids: string[]) => void;
}) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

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

  const hasMenuItems = Boolean(onDownload || onMove || onDelete);

  return (
    <div ref={containerRef} className={styles.rowActions}>
      {onView && (
        <button
          type="button"
          data-clickable=""
          data-effect="open"
          className={styles.iconBtn}
          aria-label={vaultCopy.view}
          title={vaultCopy.view}
          onClick={() => onView(doc.id)}
        >
          <Eye size={16} aria-hidden="true" />
        </button>
      )}
      {onDownload && (
        <button
          type="button"
          data-clickable=""
          data-effect="open"
          className={styles.iconBtn}
          aria-label={vaultCardCCopy.download}
          title={vaultCardCCopy.download}
          onClick={() => onDownload(doc.id)}
        >
          <Download size={16} aria-hidden="true" />
        </button>
      )}
      {hasMenuItems && (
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
      {open && hasMenuItems && (
        <div role="menu" className={styles.menuPopover}>
          {onDownload && (
            <button
              type="button"
              role="menuitem"
              data-clickable=""
              data-effect="open"
              className={styles.menuItem}
              onClick={() => { setOpen(false); onDownload(doc.id); }}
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
              onClick={() => { setOpen(false); onMove(doc.id); }}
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
              onClick={() => { setOpen(false); onDelete([doc.id]); }}
            >
              {vaultCardCCopy.delete}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

export function DocumentsTable({ documents, filters, onFiltersChange, onView, onDownload, onMove, onDelete, renderReportActions }: DocumentsTableProps) {
  const [selected, setSelected] = useState<string[]>([]);
  const members = useMemo(() => {
    const seen = new Map<string, string>();
    for (const doc of documents) {
      const id = doc.member_id ?? "family";
      if (!seen.has(id)) seen.set(id, doc.member_label);
    }
    return [...seen.entries()];
  }, [documents]);

  const kinds = useMemo(() => {
    return [...new Set(documents.map(doc => doc.kind))] as VaultKind[];
  }, [documents]);

  const funds = useMemo(() => {
    return [...new Set(documents.map(doc => doc.title))];
  }, [documents]);

  const years = useMemo(() => {
    const set = new Set<string>();
    for (const doc of documents) {
      const matches = `${doc.added_on} ${doc.period_label}`.match(/\b20\d{2}\b/g);
      if (matches) {
        for (const y of matches) set.add(y);
      }
    }
    return [...set].sort().reverse();
  }, [documents]);

  const visible = useMemo(() => filterDocuments(documents, filters), [documents, filters]);

  return (
    <section className={styles.tableCard}>
      <div className={styles.filterBar}>
        <select
          data-testid="mf-vault-filter-member"
          aria-label={vaultCopy.filters.member}
          className={styles.inp}
          value={filters.member}
          onChange={e => onFiltersChange({ ...filters, member: e.target.value })}
        >
          <option value="all">{vaultCopy.filters.member}</option>
          {members.map(([id, label]) => (
            <option key={id} value={id}>
              {capitalizeName(label)}
            </option>
          ))}
        </select>

        <select
          data-testid="mf-vault-filter-type"
          aria-label={vaultCopy.filters.type}
          className={styles.inp}
          value={filters.type}
          onChange={e => onFiltersChange({ ...filters, type: e.target.value })}
        >
          <option value="all">{vaultCopy.filters.type}</option>
          {kinds.map(kind => (
            <option key={kind} value={kind}>
              {kindLabel(kind)}
            </option>
          ))}
        </select>

        <select
          data-testid="mf-vault-filter-fund"
          aria-label={vaultCopy.filters.fund}
          className={styles.inp}
          value={filters.fund}
          onChange={e => onFiltersChange({ ...filters, fund: e.target.value })}
        >
          <option value="all">{vaultCopy.filters.fund}</option>
          {funds.map(fund => (
            <option key={fund} value={fund}>
              {fund}
            </option>
          ))}
        </select>

        <select
          data-testid="mf-vault-filter-year"
          aria-label={vaultCopy.filters.year}
          className={styles.inp}
          value={filters.year}
          onChange={e => onFiltersChange({ ...filters, year: e.target.value })}
        >
          <option value="all">{vaultCopy.filters.year}</option>
          {years.map(year => (
            <option key={year} value={year}>
              {year}
            </option>
          ))}
        </select>

        <input
          type="search"
          data-testid="mf-vault-search"
          aria-label={vaultCopy.filters.search}
          placeholder={vaultCopy.filters.search}
          className={`${styles.inp} ${styles.searchInp}`}
          value={filters.q}
          onChange={e => onFiltersChange({ ...filters, q: e.target.value })}
        />
      </div>

      {selected.some(id => documents.some(doc => doc.id === id)) && onDelete && <div data-testid="mf-vault-bulk-bar"><button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={() => onDelete(selected.filter(id => documents.some(doc => doc.id === id)))}>Delete</button></div>}
      <table className={styles.table}>
        <thead>
          <tr>
            {onDelete && <th aria-label="Select" />}
            {vaultCopy.columns.map(col => (
              <th key={col}>{col}</th>
            ))}
            {(onView || onDownload || onMove || onDelete || renderReportActions) && <th aria-label="Action" />}
          </tr>
        </thead>
        <tbody>
          {visible.map(doc => {
            const memberName = capitalizeName(doc.member_label);
            const hasRowActions = Boolean(onView || onDownload || onMove || onDelete || (doc.kind === "report" && renderReportActions));
            return (
              <tr key={doc.id} data-testid="mf-vault-doc-row" data-mira-card="vault-row">
                {onDelete && <td><input type="checkbox" data-testid="mf-vault-select" aria-label={doc.title} checked={selected.includes(doc.id)} onChange={e => setSelected(ids => e.target.checked ? [...ids, doc.id] : ids.filter(id => id !== doc.id))} /></td>}
                <td>
                  <span className={kindChipClass(doc.kind)}>{kindLabel(doc.kind)}</span>
                </td>
                <td className={styles.cellBold}>{doc.title}</td>
                <td>
                  {doc.member_id ? (
                    <span
                      className={styles.avSm}
                      style={{ background: memberAvatarColor(doc.member_id) }}
                      title={memberName}
                      aria-label={memberName}
                    >
                      {memberInitial(memberName)}
                    </span>
                  ) : (
                    <span className={styles.cellMuted}>{memberName || vaultCopy.family}</span>
                  )}
                </td>
                <td>{doc.issuer}</td>
                <td>{doc.period_label}</td>
                <td className={styles.cellMuted}>{doc.how_it_came}</td>
                <td>{doc.added_on}</td>
                {hasRowActions && (
                  <td>
                    {doc.kind === "report" && renderReportActions ? (
                      renderReportActions(doc)
                    ) : (
                      <DocumentRowActions
                        doc={doc}
                        onView={onView}
                        onDownload={onDownload}
                        onMove={onMove}
                        onDelete={onDelete}
                      />
                    )}
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}
