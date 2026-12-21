import { exploreCopy as copy } from "../exploreCopy";
import type { HistoryStatus } from "../types";

export interface ShortHistoryNoteProps {
  status: HistoryStatus | null | undefined;
  /** "page" is the boxed line on a fund page tab; "row" is a small caption under a fund's name in a list. */
  variant?: "page" | "row";
  testId?: string;
}

/** True only when the backend says the fund has too little price history; a missing status means enough. */
export function isShortHistory(status: HistoryStatus | null | undefined): status is HistoryStatus {
  return status != null && !status.sufficient;
}

export function shortHistoryText(status: HistoryStatus): string {
  if (status.nav_days <= 0) return copy.states.shortHistoryNone;
  if (status.nav_days === 1) return copy.states.shortHistoryOne;
  return copy.states.shortHistory.replace("{days}", String(status.nav_days));
}

// Owner decision 15 Dec 2026: one calm line instead of a misleading return, risk number or rank.
export function ShortHistoryNote({ status, variant = "page", testId = "ex-short-history" }: ShortHistoryNoteProps) {
  if (!isShortHistory(status)) return null;
  const text = shortHistoryText(status);
  if (variant === "row") {
    return (
      <small
        data-testid={testId}
        style={{
          display: "block",
          fontSize: "var(--type-caption-size)",
          lineHeight: "var(--type-caption-line-height)",
          color: "var(--ui-text-muted)",
          fontFamily: "var(--font-body)",
        }}
      >
        {text}
      </small>
    );
  }
  return (
    <p
      data-testid={testId}
      role="note"
      className="border border-[var(--ui-border)]"
      style={{
        margin: 0,
        background: "var(--ui-elevated)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-3) var(--space-4)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
        fontSize: "var(--type-caption-size)",
        lineHeight: "var(--type-caption-line-height)",
      }}
    >
      {text}
    </p>
  );
}
