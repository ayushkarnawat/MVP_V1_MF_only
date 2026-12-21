import { formatPercent } from "@/lib/format";
import { formatCategoryAum } from "../categoryFormat";
import { exploreHomeV3Copy as copy } from "../exploreCopy";
import type { CategoryCardProps } from "./CategoryCard.props";

function averageColor(value: string | null): string {
  if (value == null) return "var(--ui-text-muted)";
  return value.trim().startsWith("-") ? "var(--neg-text)" : "var(--pos-text)";
}

export function CategoryCard({ category, selected, onSelect, heldCount }: CategoryCardProps) {
  const schemesText =
    category.fund_count === 1
      ? copy.scheme
      : copy.schemes.replace("{count}", String(category.fund_count));

  return (
    <button
      type="button"
      data-testid="ex-home-tile"
      aria-pressed={selected}
      onClick={() => onSelect(category.key)}
      className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
      style={{
        display: "grid",
        gap: "var(--space-1)",
        alignContent: "start",
        textAlign: "left",
        padding: "var(--space-3)",
        borderRadius: "var(--radius-md)",
        border: selected ? "1px solid var(--ui-focus)" : "1px solid var(--ui-border)",
        background: selected ? "var(--ui-elevated)" : "var(--ui-card)",
        color: "var(--ui-text)",
        fontFamily: "var(--type-body-font)",
        cursor: "pointer",
      }}
    >
      <strong
        style={{
          fontFamily: "var(--type-body-medium-font)",
          fontSize: "var(--type-body-size)",
          fontWeight: "var(--type-h2-weight)",
          lineHeight: "var(--type-body-line-height)",
          color: "var(--ui-text)",
        }}
      >
        {category.name}
      </strong>
      <small
        style={{
          fontSize: "var(--type-caption-size)",
          lineHeight: "var(--type-caption-line-height)",
          color: "var(--ui-text-muted)",
        }}
      >
        {`${schemesText} · ${copy.aum} ${formatCategoryAum(category.total_aum)}`}
      </small>
      <small
        style={{
          fontSize: "var(--type-caption-size)",
          lineHeight: "var(--type-caption-line-height)",
          color: "var(--ui-text-muted)",
        }}
      >
        {copy.average}{" "}
        <strong
          style={{
            display: "inline",
            fontWeight: "var(--type-h1-weight)",
            color: averageColor(category.average_ret_3y),
          }}
        >
          {formatPercent(category.average_ret_3y)}
        </strong>
      </small>
      {heldCount !== undefined && heldCount > 0 && (
        <small
          data-testid="ex-home-tile-held"
          style={{
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            fontWeight: "var(--type-h1-weight)",
            color: "var(--pos-text)",
          }}
        >
          {copy.held.replace("{count}", String(heldCount))}
        </small>
      )}
    </button>
  );
}
