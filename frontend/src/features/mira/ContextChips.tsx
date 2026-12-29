import type { Chip } from "./types";

export interface ContextChipsProps {
  chips: Chip[];
  staticMode?: boolean;
  onChipClick?: (chip: Chip) => void;
}

export function ContextChips({ chips, staticMode = false, onChipClick }: ContextChipsProps) {
  const pageChip = chips.find(c => c.kind === "page");
  const personChip = chips.find(c => c.kind === "person");
  const periodChip = chips.find(c => c.kind === "period");

  const pageLabel = pageChip?.label ?? "Home";
  const personLabel = personChip?.label ?? "the whole family";
  const periodLabel = periodChip?.label;

  return (
    <div className="mira-look">
      Looking at {pageLabel} for{" "}
      <button
        type="button"
        tabIndex={staticMode ? -1 : undefined}
        onClick={() => personChip && onChipClick?.(personChip)}
      >
        {personLabel}
      </button>
      {periodLabel ? `, ${periodLabel}` : null}
    </div>
  );
}
