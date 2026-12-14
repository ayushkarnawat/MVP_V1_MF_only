import type { CSSProperties } from "react";
import { exploreHoldingsTrackerCopy as copy } from "../exploreCopy";
import type { HoldingChangeRow } from "../types";
import type { ChangeBadgeProps } from "./ChangeBadge.props";

const fill = (template: string, values: Record<string, string | number>) =>
  template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));

const TONE_STYLES: Record<HoldingChangeRow["kind"], Pick<CSSProperties, "background" | "color">> = {
  increased: { background: "var(--pos-bg)", color: "var(--pos-text)" },
  new: { background: "var(--pos-bg)", color: "var(--pos-text)" },
  decreased: { background: "var(--neg-bg)", color: "var(--neg-text)" },
  exited: { background: "var(--neg-bg)", color: "var(--neg-text)" },
  unchanged: { background: "var(--ui-card)", color: "var(--ui-text-muted)" },
  renamed: { background: "var(--ui-card)", color: "var(--ui-text-muted)" },
  demerger: { background: "var(--ui-card)", color: "var(--ui-text-muted)" },
  no_comparison: { background: "var(--ui-card)", color: "var(--ui-text-muted)" },
};

export function ChangeBadge({ kind, wasName }: ChangeBadgeProps) {
  const label =
    kind === "renamed" && wasName !== null
      ? fill(copy.badgeRenamed, { was: wasName })
      : copy.badge[kind];

  const tone = kind === "increased" ? "pos" : kind === "decreased" ? "neg" : undefined;

  return (
    <span
      data-testid="ex-track-badge"
      data-kind={kind}
      {...(tone ? { "data-tone": tone } : {})}
      style={{
        display: "inline-flex",
        alignItems: "center",
        padding: "var(--space-1) var(--space-2)",
        borderRadius: "var(--radius-sm)",
        fontFamily: "var(--font-body)",
        fontSize: "var(--type-caption-size)",
        fontWeight: "var(--type-h2-weight)",
        lineHeight: "var(--type-caption-line-height)",
        whiteSpace: "nowrap",
        ...TONE_STYLES[kind],
      }}
    >
      {label}
    </span>
  );
}
