import { useId, useState } from "react";
import { ChevronRight } from "lucide-react";
import type { RiskDiagnosticsProps } from "./RiskDiagnostics.props";
import { riskDiagnosticsCopy } from "./riskDiagnosticsCopy";
import { formatDiagnostic } from "./riskDiagnosticsLogic";

export function RiskDiagnostics({ displayOnly }: RiskDiagnosticsProps) {
  const [isOpen, setIsOpen] = useState(false);
  const panelId = useId();

  if (!displayOnly || Object.keys(displayOnly).length === 0) {
    return null;
  }

  return (
    <div
      data-testid="risk-diagnostics"
      style={{
        background: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-lg)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
      }}
    >
      <button
        type="button"
        data-testid="risk-diagnostics-toggle"
        aria-expanded={isOpen}
        aria-controls={panelId}
        onClick={() => setIsOpen((prev) => !prev)}
        className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
        style={{
          width: "100%",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
          padding: "var(--space-3) var(--space-4)",
          background: "transparent",
          border: "none",
          borderRadius: "var(--radius-lg)",
          cursor: "pointer",
          fontFamily: "var(--type-body-medium-font)",
          fontSize: "var(--type-body-medium-size)",
          fontWeight: "var(--type-body-medium-weight)",
          lineHeight: "var(--type-body-medium-line-height)",
          color: "var(--ui-text)",
          textAlign: "left",
        }}
      >
        <span>{riskDiagnosticsCopy.title}</span>
        <ChevronRight
          size={16}
          aria-hidden="true"
          style={{
            flexShrink: 0,
            color: "var(--ui-text-muted)",
            transform: isOpen ? "rotate(90deg)" : "rotate(0deg)",
            transition: "transform var(--motion-fast)",
          }}
        />
      </button>

      <div
        id={panelId}
        hidden={!isOpen}
        style={{
          borderTop: "1px solid var(--ui-divider)",
          padding: "0 var(--space-4)",
        }}
      >
        <dl style={{ margin: 0 }}>
          {riskDiagnosticsCopy.rows.map(({ key, label }, index) => (
            <div
              key={key}
              data-testid={`risk-diagnostics-row-${key}`}
              style={{
                display: "flex",
                alignItems: "baseline",
                justifyContent: "space-between",
                gap: "var(--space-3)",
                padding: "var(--space-2) 0",
                borderTop: index > 0 ? "1px solid var(--ui-divider)" : "none",
              }}
            >
              <dt
                style={{
                  fontSize: "var(--type-caption-size)",
                  lineHeight: "var(--type-caption-line-height)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {label}
              </dt>
              <dd
                style={{
                  margin: 0,
                  fontSize: "var(--type-caption-size)",
                  fontWeight: "var(--type-h1-weight)",
                  lineHeight: "var(--type-caption-line-height)",
                  color: "var(--ui-text)",
                  fontVariantNumeric: "tabular-nums",
                  textAlign: "right",
                  whiteSpace: "nowrap",
                }}
              >
                {formatDiagnostic(key, displayOnly[key] ?? null)}
              </dd>
            </div>
          ))}
        </dl>
      </div>
    </div>
  );
}
