import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import type { FocusEvent } from "react";
import { exploreCopy as copy } from "../exploreCopy";

export interface LimitedDataTipProps {
  missing: string[];
}

export function LimitedDataTip({ missing }: LimitedDataTipProps) {
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  // Escape hides the tip even while the pointer or focus is still on it; the next enter or focus shows it again.
  const [dismissed, setDismissed] = useState(false);
  const [alignRight, setAlignRight] = useState(false);
  const tooltipId = useId();
  const tooltipRef = useRef<HTMLDivElement>(null);
  const open = (hovered || focused) && !dismissed;

  // WCAG 1.4.13: Escape closes the tip wherever focus is while it is open, not only on the trigger.
  useEffect(() => {
    if (!open) return undefined;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setDismissed(true);
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open]);

  // Flip to the right edge when the tip would run off the viewport. Measured after render, before paint.
  useLayoutEffect(() => {
    if (!open) {
      setAlignRight(false);
      return;
    }
    const node = tooltipRef.current;
    if (node && node.getBoundingClientRect().right > window.innerWidth) {
      setAlignRight(true);
    }
  }, [open]);

  if (missing.length === 0) {
    return null;
  }

  function handleBlur(event: FocusEvent<HTMLSpanElement>) {
    // Focus moving inside the wrapper (for example onto the tip) is not a blur of the whole control.
    if (event.relatedTarget instanceof Node && event.currentTarget.contains(event.relatedTarget)) return;
    setFocused(false);
  }

  return (
    // Hover and blur live on the wrapper so the pointer can travel from the trigger onto the tip without closing it.
    <span
      onMouseEnter={() => {
        setHovered(true);
        setDismissed(false);
      }}
      onMouseLeave={() => setHovered(false)}
      onFocus={() => {
        setFocused(true);
        setDismissed(false);
      }}
      onBlur={handleBlur}
      style={{
        position: "relative",
        display: "inline-flex",
        alignItems: "center",
        fontFamily: "var(--font-body)",
      }}
    >
      <button
        type="button"
        data-testid="ex-state-limited"
        aria-describedby={open ? tooltipId : undefined}
        className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
        style={{
          border: "none",
          background: "var(--warn-bg)",
          color: "var(--warn-text)",
          borderRadius: "999px",
          padding: "var(--space-1) var(--space-2)",
          fontSize: "var(--type-caption-size)",
          fontWeight: "var(--type-h1-weight)",
          cursor: "pointer",
        }}
      >
        {copy.states.limitedData}
      </button>
      {open && (
        // Padding (not margin) makes the gap under the trigger part of the wrapper, so hover survives the crossing.
        <div
          ref={tooltipRef}
          data-testid="ex-state-limited-popover"
          style={{
            position: "absolute",
            top: "100%",
            ...(alignRight ? { right: 0 } : { left: 0 }),
            paddingTop: "var(--space-2)",
            zIndex: 10,
          }}
        >
          <div
            id={tooltipId}
            role="tooltip"
            style={{
              background: "var(--ui-tooltip-bg)",
              color: "var(--ui-tooltip-text)",
              borderRadius: "var(--radius-sm)",
              padding: "var(--space-2) var(--space-3)",
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              boxShadow: "var(--shadow-md)",
              width: "max-content",
              maxWidth: "calc(var(--space-16) * 4)",
            }}
          >
            {missing.join(" ")}
          </div>
        </div>
      )}
    </span>
  );
}
