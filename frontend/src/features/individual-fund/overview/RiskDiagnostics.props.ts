export interface RiskDiagnosticsProps {
  displayOnly: Record<string, string | null>;
}

/**
 * SF-1: empty or runtime-missing displayOnly renders nothing. Otherwise root
 * data-testid="risk-diagnostics" follows the shared Explore score card.
 * A real button data-testid="risk-diagnostics-toggle", named by
 * riskDiagnosticsCopy.title, starts aria-expanded=false and controls a hidden
 * panel. Clicking toggles aria-expanded and panel visibility; keyboard works.
 * Eight labelled rows, in riskDiagnosticsCopy.rows order, have test IDs
 * risk-diagnostics-row-<key>. Format with formatDiagnostic; missing/null = —.
 * Use host tokens, both themes, visible focus and reduced-motion support.
 */
