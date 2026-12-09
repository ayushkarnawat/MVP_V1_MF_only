export function formatDiagnostic(key: string, value: string | null): string {
  if (value == null) return "—";
  if (key === "max_drawdown" || key === "alpha" || key === "tracking_error") return `${value}%`;
  if (key === "ter_vs_median_bps") return `${value} bps`;
  return value;
}
