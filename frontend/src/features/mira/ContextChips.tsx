import { MIRA_COPY } from "./copy";
import type { Chip, Lang } from "./types";

export interface ContextChipsProps {
  chips: Chip[];
  language?: Lang;
  staticMode?: boolean;
  onChipClick?: (chip: Chip) => void;
}

export function ContextChips({ chips, language = "en", staticMode = false, onChipClick }: ContextChipsProps) {
  const copy = MIRA_COPY[language];
  const pageChip = chips.find(c => c.kind === "page");
  const personChip = chips.find(c => c.kind === "person");
  const periodChip = chips.find(c => c.kind === "period");

  const pageLabel = pageChip?.label ?? "Home";
  const personLabel = personChip?.label ?? copy.wholeFamily;
  const periodLabel = periodChip?.label;

  return (
    <div className="mira-look">
      {`${copy.lookingAt} ${pageLabel}${copy.forWord}`}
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
