import type { HeldRow, ReviewAction, ReviewBody } from "./types";

export function selectionState(rows: readonly HeldRow[], selected?: readonly string[], toggle?: string) {
  const ids = new Set(selected ?? rows.map(row => row.scheme_id));
  if (toggle !== undefined) {
    if (ids.has(toggle)) ids.delete(toggle);
    else ids.add(toggle);
  }
  const current = rows.filter(row => ids.has(row.scheme_id)).map(row => row.scheme_id);
  return { selected: current, allSelected: rows.length > 0 && current.length === rows.length, disabled: current.length === 0 };
}

export function bodyFor(
  _action: ReviewAction,
  rows: readonly HeldRow[],
  selected: readonly string[],
  asOf: string | null,
  reason: string,
): ReviewBody {
  return { as_of: asOf, scheme_ids: selectionState(rows, selected).selected, reason: reason.trim() };
}

export function bandWordFor(row: HeldRow): string {
  return row.new_band;
}
