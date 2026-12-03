import { useMemo, useState } from "react";
import styles from "./vault.module.css";
import { vaultCopy } from "./vaultCopy";
import { filterDocuments, kindLabel } from "./vaultLogic";
import type { DocumentsTableProps, VaultKind } from "./vaultTypes";

export function DocumentsTable({ documents, filters, onFiltersChange, onView, onDelete, renderReportActions }: DocumentsTableProps) {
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
              {label}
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
            {onView && <th aria-label="Action" />}
          </tr>
        </thead>
        <tbody>
          {visible.map(doc => (
            <tr key={doc.id} data-testid="mf-vault-doc-row">
              {onDelete && <td><input type="checkbox" data-testid="mf-vault-select" aria-label={doc.title} checked={selected.includes(doc.id)} onChange={e => setSelected(ids => e.target.checked ? [...ids, doc.id] : ids.filter(id => id !== doc.id))} /></td>}
              <td>
                <span className={`${styles.chip} ${styles.chipInfo}`}>{kindLabel(doc.kind)}</span>
              </td>
              <td>{doc.title}</td>
              <td>{doc.member_label}</td>
              <td>{doc.issuer}</td>
              <td>{doc.period_label}</td>
              <td>{doc.how_it_came}</td>
              <td>{doc.added_on}</td>
              {onView && <td>{doc.kind === "report" && renderReportActions ? renderReportActions(doc) : <button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={() => onView(doc.id)}>{vaultCopy.view}</button>}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
