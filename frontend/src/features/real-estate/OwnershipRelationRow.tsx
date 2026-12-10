import { realEstateLoanRentCopy } from "./realEstateLoanRentCopy";
import type { Owner } from "./loanRent.props";

export interface OwnershipRelationRowProps {
  value: Owner;
  onChange: (next: Owner) => void;
}

export function OwnershipRelationRow({ value, onChange }: OwnershipRelationRowProps) {
  const copy = realEstateLoanRentCopy.owners;

  return (
    <div
      role="row"
      className="grid grid-cols-3 items-center gap-[var(--space-3)] border-t border-[var(--ui-divider)] py-[var(--space-2)] text-sm font-body text-[var(--ui-text)]"
    >
      <div role="cell" className="flex flex-wrap items-center gap-[var(--space-2)]">
        <span>{copy.outsider}</span>
        <span className="inline-flex items-center rounded-full border border-[var(--ui-border)] px-2 py-0.5 text-xs font-semibold text-[var(--ui-text-muted)]">
          {copy.outside}
        </span>
      </div>

      <div role="cell">
        <select
          aria-label={copy.relation}
          value={value.relation ?? copy.relations[copy.relations.length - 1]}
          onChange={(e) => onChange({ ...value, relation: e.target.value })}
          className="rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-2)] py-[var(--space-1)] text-sm text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
        >
          {copy.relations.map((rel) => (
            <option key={rel} value={rel}>
              {rel}
            </option>
          ))}
        </select>
      </div>

      <div role="cell" className="flex items-center justify-end gap-[var(--space-1)]">
        <input
          type="text"
          inputMode="decimal"
          aria-label="Share of outside co-owner"
          value={value.share_pct}
          onChange={(e) => onChange({ ...value, share_pct: e.target.value })}
          className="w-16 rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-2)] py-[var(--space-1)] text-right text-sm text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
        />
        <span>%</span>
      </div>
    </div>
  );
}
