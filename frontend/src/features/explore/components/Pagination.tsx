import { exploreListCopy } from "../exploreCopy";

export type PaginationProps = { page: number; pages: number; onPage: (page: number) => void };

export function Pagination({ page, pages, onPage }: PaginationProps) {
  if (pages <= 1) return null;
  const current = Math.min(pages, Math.max(1, page));
  const buttonClass = "focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:enabled:bg-[var(--ui-row-hover)] disabled:text-[var(--ui-disabled-text)] disabled:cursor-not-allowed rounded-[var(--radius-sm)] px-[var(--space-3)] py-[var(--space-2)]";
  return (
    <nav data-testid="ex-pagination" aria-label={exploreListCopy.paginationLabel} style={{ display: "flex", alignItems: "center", gap: "var(--space-3)", color: "var(--ui-text)", fontFamily: "var(--font-body)", fontSize: "var(--type-body-size)" }}>
      <button type="button" data-testid="ex-pagination-prev" className={buttonClass} disabled={current === 1} onClick={() => onPage(current - 1)}>{exploreListCopy.previous}</button>
      <span aria-live="polite" data-testid="ex-pagination-status">{exploreListCopy.pageOf(current, pages)}</span>
      <button type="button" data-testid="ex-pagination-next" className={buttonClass} disabled={current === pages} onClick={() => onPage(current + 1)}>{exploreListCopy.next}</button>
    </nav>
  );
}
