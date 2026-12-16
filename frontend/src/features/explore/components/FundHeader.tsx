import type { ReactNode } from "react";
import { SchemeLogo } from "@/components/SchemeLogo";
import { planPill, shortCategory } from "@/features/individual-fund/fundFormat";
import { exploreCopy as copy } from "../exploreCopy";
import type { SummaryResponse } from "../types";

export interface FundHeaderProps {
  summary: SummaryResponse;
  held: boolean;
  notScoredChip?: string | null;
  onNote?: () => void;
  star?: ReactNode;
  compare?: ReactNode;
}

export function FundHeader({ summary, held, notScoredChip, onNote, star, compare }: FundHeaderProps) {
  const { scheme } = summary;
  const pills = [
    planPill(scheme.plan),
    shortCategory(scheme.category),
    scheme.amc_name,
  ].filter(Boolean);

  return (
    <header
      data-testid="ex-fund-header"
      style={{
        display: "flex",
        flexWrap: "wrap",
        alignItems: "flex-start",
        justifyContent: "space-between",
        gap: "var(--space-4)",
        fontFamily: "var(--font-body)",
      }}
    >
      <div style={{ display: "flex", alignItems: "flex-start", gap: "var(--space-3)" }}>
        <SchemeLogo
          amcName={scheme.amc_name}
          schemeName={scheme.name}
          size="lg"
        />
        <div style={{ display: "grid", gap: "var(--space-2)" }}>
          <h1
            style={{
              margin: 0,
              fontFamily: "var(--type-h2-font)",
              fontSize: "var(--type-h2-size)",
              fontWeight: "var(--type-h1-weight)",
              lineHeight: "var(--type-h2-line-height)",
              color: "var(--ui-text)",
            }}
          >
            {scheme.name}
          </h1>
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              gap: "var(--space-2)",
            }}
          >
            {pills.map((pill) => (
              <span
                key={pill}
                className="rounded-full"
                style={{
                  padding: "var(--space-1) var(--space-2)",
                  background: "var(--ui-elevated)",
                  border: "1px solid var(--ui-border)",
                  fontSize: "var(--type-caption-size)",
                  fontWeight: "var(--type-body-medium-weight)",
                  lineHeight: "var(--type-caption-line-height)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {pill}
              </span>
            ))}
            {held ? (
              <span
                data-testid="ex-fund-held-badge"
                className="rounded-full"
                style={{
                  padding: "var(--space-1) var(--space-2)",
                  background: "var(--pos-bg)",
                  color: "var(--pos-text)",
                  fontSize: "var(--type-caption-size)",
                  fontWeight: "var(--type-body-medium-weight)",
                  lineHeight: "var(--type-caption-line-height)",
                }}
              >
                {copy.alreadyHeld}
              </span>
            ) : (
              <span
                className="rounded-full"
                style={{
                  padding: "var(--space-1) var(--space-2)",
                  background: "var(--pos-bg)",
                  color: "var(--pos-text)",
                  fontSize: "var(--type-caption-size)",
                  fontWeight: "var(--type-body-medium-weight)",
                  lineHeight: "var(--type-caption-line-height)",
                }}
              >
                {copy.notHeld}
              </span>
            )}
            {notScoredChip && (
              <span
                data-testid="qf-sc-not-scored-chip"
                className="rounded-full"
                style={{
                  padding: "var(--space-1) var(--space-2)",
                  background: "var(--ui-card)",
                  color: "var(--ui-text-muted)",
                  fontSize: "var(--type-caption-size)",
                  fontWeight: "var(--type-body-medium-weight)",
                  lineHeight: "var(--type-caption-line-height)",
                }}
              >
                {notScoredChip}
              </span>
            )}
          </div>
        </div>
      </div>

      {(star || compare || onNote) && (
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "var(--space-2)" }}>
          {star}
          {compare}
          {onNote && (
            <button
              type="button"
              onClick={onNote}
              className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)]"
              style={{
                padding: "var(--space-2) var(--space-3)",
                background: "var(--ui-elevated)",
                border: "1px solid var(--ui-border)",
                borderRadius: "var(--radius-sm)",
                color: "var(--ui-text)",
                fontFamily: "var(--font-body)",
                fontSize: "var(--type-caption-size)",
                fontWeight: "var(--type-body-medium-weight)",
                cursor: "pointer",
              }}
            >
              {copy.fund.note}
            </button>
          )}
        </div>
      )}
    </header>
  );
}
