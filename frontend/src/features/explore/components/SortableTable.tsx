import { Fragment, type ReactNode } from "react";

export type SortState = { key: string; dir: "asc" | "desc" };
export type SortableColumn<T> = {
  key: string; label: string; render: (row: T) => ReactNode;
  sortable?: boolean; firstDir?: "asc" | "desc"; align?: "start" | "end";
  /** Optional header-cell data-testid (e.g. `ex-cat-col-score`); omitted means no id on the `th`. */
  testId?: string;
};
export type SortableTableProps<T> = {
  columns: SortableColumn<T>[]; rows: readonly T[]; sort: SortState | null;
  onSort: (next: SortState) => void; rowKey: (row: T) => string;
  ariaLabel?: string; empty?: ReactNode;
  /** Optional body-row data-testid: a string is used as-is on every row (e.g. `ex-stock-row`), a function per row. Default `ex-table-row-{key}`. */
  rowTestId?: string | ((row: T) => string);
  /** Optional extra body rows rendered right after a row (e.g. a list row's expanded variants). */
  afterRow?: (row: T) => ReactNode;
};

export function SortableTable<T>({ columns, rows, sort, onSort, rowKey, ariaLabel, empty, rowTestId, afterRow }: SortableTableProps<T>) {
  const rowId = (row: T) => rowTestId === undefined ? `ex-table-row-${rowKey(row)}` : typeof rowTestId === "string" ? rowTestId : rowTestId(row);
  return (
    <table data-testid="ex-table" aria-label={ariaLabel} style={{ width: "100%", borderCollapse: "collapse", color: "var(--ui-text)", fontFamily: "var(--font-body)", fontSize: "var(--type-body-size)", fontVariantNumeric: "tabular-nums" }}>
      <thead>
        <tr>{columns.map(column => (
          <th key={column.key} data-testid={column.testId} scope="col" aria-sort={column.sortable ? sort?.key === column.key ? sort.dir === "asc" ? "ascending" : "descending" : "none" : undefined}
            style={{ textAlign: column.align ?? "start", padding: "var(--space-3)", background: "var(--ui-card)", fontWeight: "var(--type-body-medium-weight)" }}>
            {column.sortable ? (
              <button type="button" data-testid={`ex-table-sort-${column.key}`}
                className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)]"
                style={{ color: "inherit", font: "inherit", borderRadius: "var(--radius-sm)", padding: "var(--space-1)" }}
                onClick={() => onSort({ key: column.key, dir: sort?.key === column.key ? sort.dir === "asc" ? "desc" : "asc" : column.firstDir ?? "desc" })}>
                {column.label}
              </button>
            ) : column.label}
          </th>
        ))}</tr>
      </thead>
      <tbody>
        {rows.length ? rows.map(row => (
          <Fragment key={rowKey(row)}>
            <tr data-testid={rowId(row)} className="hover:bg-[var(--ui-row-hover)]">
              {columns.map(column => <td key={column.key} style={{ textAlign: column.align ?? "start", padding: "var(--space-3)" }}>{column.render(row)}</td>)}
            </tr>
            {afterRow?.(row)}
          </Fragment>
        )) : <tr data-testid="ex-table-empty"><td colSpan={columns.length} style={{ padding: "var(--space-3)" }}>{empty}</td></tr>}
      </tbody>
    </table>
  );
}
