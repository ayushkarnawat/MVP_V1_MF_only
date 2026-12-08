import { Link } from "react-router";
import { SchemeLogo } from "@/components/SchemeLogo";
import { formatPercent } from "@/lib/format";
import { exploreVariantCopy as copy } from "../exploreCopy";
import type { OptionKind } from "../types";
import type {
  HeldVariantTagProps,
  ListVariant,
  VariantRowsProps,
  VariantToggleProps,
} from "./VariantRows.props";

const EXCLUDES_PAYOUTS_OPTIONS: ReadonlySet<OptionKind> = new Set([
  "idcw_payout",
  "idcw_reinvest",
  "bonus",
]);

function planLabel(plan: ListVariant["plan"]): string {
  if (plan === "direct") return copy.direct;
  if (plan === "regular") return copy.regular;
  return "";
}

function optionLabel(option: ListVariant["option"]): string {
  switch (option) {
    case "growth":
      return copy.growth;
    case "idcw_payout":
      return copy.idcwPayout;
    case "idcw_reinvest":
      return copy.idcwReinvest;
    case "bonus":
      return copy.bonus;
    case "other":
      return copy.other;
    default:
      return "";
  }
}

export function VariantToggle({
  count,
  expanded,
  onToggle,
  controlsId,
  fundName,
}: VariantToggleProps) {
  if (count <= 1) return null;

  const controlIds = Array.from(
    { length: count - 1 },
    (_, index) => `${controlsId}-${index}`,
  ).join(" ");

  const ariaLabel = expanded
    ? copy.hide.replace("{fund}", fundName)
    : copy.show.replace("{count}", String(count)).replace("{fund}", fundName);

  return (
    <button
      type="button"
      data-testid="ex-variant-toggle"
      aria-expanded={expanded}
      aria-controls={controlIds}
      aria-label={ariaLabel}
      onClick={onToggle}
      className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "var(--space-1)",
        border: "none",
        borderRadius: "999px",
        paddingBlock: "var(--space-1)",
        paddingInline: "var(--space-2)",
        background: "var(--pos-bg)",
        color: "var(--pos-text)",
        fontFamily: "var(--font-body)",
        fontSize: "var(--type-caption-size)",
        fontWeight: "var(--type-h2-weight)",
        lineHeight: "var(--type-caption-line-height)",
        cursor: "pointer",
      }}
    >
      <span>{copy.count.replace("{count}", String(count))}</span>
      <span aria-hidden="true">{expanded ? "▴" : "▾"}</span>
    </button>
  );
}

export function HeldVariantTag({ plan }: HeldVariantTagProps) {
  const planText = plan === "direct" ? copy.direct : copy.regular;

  return (
    <span
      data-testid="ex-variant-held"
      style={{
        display: "inline-flex",
        alignItems: "center",
        paddingBlock: "var(--space-1)",
        paddingInline: "var(--space-2)",
        borderRadius: "999px",
        background: "var(--pos-bg)",
        color: "var(--pos-text)",
        fontFamily: "var(--font-body)",
        fontSize: "var(--type-caption-size)",
        fontWeight: "var(--type-body-medium-weight)",
        lineHeight: "var(--type-caption-line-height)",
      }}
    >
      {copy.held.replace("{plan}", planText)}
    </span>
  );
}

// this_list: the variant is ranked in the listed fund's own row, so its rank cell stays empty.
// Only not_ranked shows the dash.
function variantRankText(variant: ListVariant): string | null {
  if (variant.rank_scope === "this_list") return null;
  if (variant.rank_scope === "other_plan" && variant.plan !== null) {
    return copy.ofPlan.replace("{plan}", planLabel(variant.plan));
  }
  return copy.unranked;
}

export function VariantRows({
  id,
  variants,
  columns,
  showRank,
}: VariantRowsProps) {
  return (
    <>
      {variants.map((variant, index) => {
        const label = [planLabel(variant.plan), optionLabel(variant.option)]
          .filter(Boolean)
          .join(" ");
        const linkAriaLabel = label ? `${label}, ${variant.name}` : variant.name;
        const showExcludes =
          variant.option !== null && EXCLUDES_PAYOUTS_OPTIONS.has(variant.option);

        return (
          <tr
            key={variant.scheme_id}
            id={`${id}-${index}`}
            data-testid="ex-variant-row"
            className="hover:bg-[var(--ui-row-hover)]"
          >
            {columns.map((column) => {
              if (column === "rank") {
                if (!showRank) return null;
                const rankText = variantRankText(variant);
                return (
                  <td
                    key={column}
                    data-testid="ex-variant-rank"
                    style={{
                      textAlign: "center",
                      paddingBlock: "var(--space-2)",
                      paddingInline: "var(--space-3)",
                    }}
                  >
                    {rankText !== null && (
                      <span
                        style={{
                          display: "inline-flex",
                          alignItems: "center",
                          justifyContent: "center",
                          minHeight: "var(--space-6)",
                          paddingBlock: 0,
                          paddingInline: "var(--space-2)",
                          borderRadius: "var(--radius-sm)",
                          background: "var(--ui-card)",
                          color: "var(--ui-text-muted)",
                          border: "1px solid var(--ui-divider)",
                          fontFamily: "var(--font-body)",
                          fontSize: "var(--type-caption-size)",
                          fontWeight: "var(--type-body-medium-weight)",
                          lineHeight: "var(--type-caption-line-height)",
                        }}
                      >
                        {rankText}
                      </span>
                    )}
                  </td>
                );
              }

              if (column === "fund") {
                return (
                  <td
                    key={column}
                    style={{
                      textAlign: "start",
                      paddingTop: "var(--space-2)",
                      paddingBottom: "var(--space-2)",
                      paddingRight: "var(--space-3)",
                      paddingLeft: "var(--space-6)",
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "var(--space-2)",
                        flexWrap: "wrap",
                      }}
                    >
                      <SchemeLogo
                        amcName={variant.amc_name}
                        schemeName={variant.name}
                        size="sm"
                      />
                      <span
                        style={{
                          display: "flex",
                          flexDirection: "column",
                          minWidth: 0,
                        }}
                      >
                        <Link
                          to={`/explore/funds/${variant.scheme_id}`}
                          aria-label={linkAriaLabel}
                          className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] no-underline hover:underline motion-reduce:transition-none"
                          style={{
                            color: "var(--ui-text)",
                            fontFamily: "var(--font-body)",
                            fontSize: "var(--type-body-size)",
                            fontWeight: "var(--type-h2-weight)",
                            lineHeight: "var(--type-body-line-height)",
                            borderRadius: "var(--radius-sm)",
                          }}
                        >
                          {label || variant.name}
                        </Link>
                        <small
                          style={{
                            color: "var(--ui-text-muted)",
                            fontFamily: "var(--font-body)",
                            fontSize: "var(--type-caption-size)",
                            lineHeight: "var(--type-caption-line-height)",
                          }}
                        >
                          {variant.amc_name}
                        </small>
                      </span>
                      {showExcludes && (
                        <span
                          data-testid="ex-variant-excludes"
                          style={{
                            display: "inline-flex",
                            alignItems: "center",
                            paddingBlock: 0,
                            paddingInline: "var(--space-2)",
                            borderRadius: "999px",
                            border: "1px solid var(--ui-divider)",
                            background: "var(--ui-card)",
                            color: "var(--ui-text-muted)",
                            fontFamily: "var(--font-body)",
                            fontSize: "var(--type-caption-size)",
                            fontWeight: "var(--type-body-medium-weight)",
                            lineHeight: "var(--type-caption-line-height)",
                          }}
                        >
                          {copy.excludes}
                        </span>
                      )}
                    </div>
                  </td>
                );
              }

              if (column === "ret_1y" || column === "ret_3y") {
                const raw = column === "ret_1y" ? variant.ret_1y : variant.ret_3y;
                return (
                  <td
                    key={column}
                    style={{
                      textAlign: "end",
                      paddingBlock: "var(--space-2)",
                      paddingInline: "var(--space-3)",
                      color: "var(--ui-text)",
                      fontFamily: "var(--font-body)",
                      fontSize: "var(--type-body-size)",
                      lineHeight: "var(--type-body-line-height)",
                      fontVariantNumeric: "tabular-nums",
                    }}
                  >
                    {formatPercent(raw)}
                  </td>
                );
              }

              return (
                <td
                  key={column}
                  style={{
                    paddingBlock: "var(--space-2)",
                    paddingInline: "var(--space-3)",
                  }}
                />
              );
            })}
          </tr>
        );
      })}
    </>
  );
}
