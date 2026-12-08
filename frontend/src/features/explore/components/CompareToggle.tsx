import { useCompareTray } from "../useCompareTray";
import { exploreCompareCopy as copy } from "../exploreCopy";
import type { CompareToggleProps } from "./CompareToggle.props";

export function CompareToggle({ schemeId, fundName }: CompareToggleProps) {
  const tray = useCompareTray();
  const inTray = tray.has(schemeId);
  const isFull = !inTray && tray.full;

  const label = inTray ? copy.toggleIn : isFull ? copy.toggleFull : copy.toggleAdd;

  function handleClick() {
    if (isFull) return;
    if (inTray) {
      tray.remove(schemeId);
    } else {
      tray.add(schemeId);
    }
  }

  return (
    <button
      type="button"
      data-testid="ex-compare-toggle"
      aria-label={`${label}, ${fundName}`}
      aria-pressed={inTray}
      aria-disabled={isFull ? "true" : undefined}
      onClick={handleClick}
      className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
      style={{
        display: "inline-flex",
        alignItems: "center",
        padding: "var(--space-1) var(--space-2)",
        borderRadius: "var(--radius-sm)",
        border: inTray
          ? "1px solid var(--pos)"
          : isFull
            ? "1px solid var(--ui-disabled-border)"
            : "1px solid var(--ui-border)",
        backgroundColor: inTray ? "var(--pos-bg)" : "var(--ui-elevated)",
        color: inTray
          ? "var(--pos-text)"
          : isFull
            ? "var(--ui-disabled-text)"
            : "var(--ui-text)",
        fontFamily: "var(--font-body)",
        fontSize: "var(--type-caption-size)",
        fontWeight: "var(--type-body-medium-weight)",
        lineHeight: "var(--type-caption-line-height)",
        cursor: isFull ? "not-allowed" : "pointer",
        whiteSpace: "nowrap",
      }}
    >
      {label}
    </button>
  );
}
