import { useState } from "react";
import { exploreWatchlistCopy as copy } from "../exploreCopy";
import { useWatchlist } from "../useWatchlist";
import type { WatchStarProps } from "./WatchStar.props";

export function WatchStar({ schemeId, fundName, variant = "pill" }: WatchStarProps) {
  const { has, add, remove, error } = useWatchlist();
  const [pending, setPending] = useState(false);

  const present = has(schemeId);

  async function handleClick() {
    if (pending) return;
    setPending(true);
    try {
      if (present) {
        await remove(schemeId);
      } else {
        await add(schemeId);
      }
    } finally {
      setPending(false);
    }
  }

  const iconLabel = present
    ? copy.removeLabel.replace("{fund}", fundName)
    : copy.addLabel.replace("{fund}", fundName);

  const glyph = present ? copy.inWatchlist.charAt(0) : copy.add.charAt(0);
  const label = present ? copy.inWatchlist : copy.add;

  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "var(--space-2)",
      }}
    >
      <button
        type="button"
        data-testid="ex-watch-star"
        aria-pressed={present}
        aria-label={variant === "icon" ? iconLabel : undefined}
        // aria-disabled (not disabled) keeps keyboard focus on the star while a
        // write is in flight; handleClick's pending guard blocks repeat clicks.
        aria-disabled={pending ? "true" : undefined}
        onClick={handleClick}
        className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
        style={
          variant === "icon"
            ? {
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                padding: "var(--space-1)",
                border: "none",
                borderRadius: "var(--radius-sm)",
                background: "transparent",
                color: present ? "var(--warn)" : "var(--ui-text-muted)",
                fontFamily: "var(--type-body-font)",
                fontSize: "var(--type-body-size)",
                lineHeight: "var(--type-body-line-height)",
                cursor: "pointer",
                transition: "color var(--motion-fast)",
              }
            : {
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                padding: "var(--space-1) var(--space-3)",
                border: "1px solid var(--ui-border)",
                borderRadius: "var(--radius-sm)",
                background: "var(--ui-elevated)",
                color: "var(--ui-text)",
                fontFamily: "var(--type-body-font)",
                fontSize: "var(--type-caption-size)",
                fontWeight: "var(--type-h2-weight)",
                lineHeight: "var(--type-caption-line-height)",
                cursor: "pointer",
                transition: "border-color var(--motion-fast), background var(--motion-fast)",
              }
        }
      >
        {variant === "icon" ? glyph : label}
      </button>
      {error && (
        <span
          data-testid="ex-watch-error"
          role="status"
          style={{
            fontFamily: "var(--type-body-font)",
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--neg-text)",
          }}
        >
          {error}
        </span>
      )}
    </span>
  );
}
