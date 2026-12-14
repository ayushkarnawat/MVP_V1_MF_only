import { SchemeLogo } from "@/components/SchemeLogo";
import { planPill, shortCategory } from "@/features/individual-fund/fundFormat";
import type { FundResultRowProps as BaseProps } from "./FundResultRow.props";
import { HeldBadge } from "./HeldBadge";

// BaseProps (the card's contract) is the shared part; the extras are wiring from SearchGroups.
export interface FundResultRowProps extends BaseProps {
  id?: string;
  onSelect?: (schemeId: string) => void;
  onMouseMove?: () => void;
}

export function FundResultRow({
  row,
  selected,
  id,
  onSelect,
  onMouseMove,
}: FundResultRowProps) {
  const metaParts = [
    planPill(row.plan),
    shortCategory(row.category),
    row.amc_name,
  ].filter(Boolean);

  return (
    <div
      id={id}
      data-testid="ex-search-row"
      role="option"
      aria-selected={selected}
      className={`ex-search-row${selected ? " is-selected" : ""}`}
      onMouseDown={(event) => event.preventDefault()}
      onMouseMove={onMouseMove}
      onClick={() => onSelect?.(row.scheme_id)}
    >
      <SchemeLogo amcName={row.amc_name} schemeName={row.name} size="sm" />
      <span className="ex-search-row-text">
        <span className="ex-search-row-name">{row.name}</span>
        <small className="ex-search-row-meta">{metaParts.join(" · ")}</small>
      </span>
      <HeldBadge held={row.held} />
    </div>
  );
}
