export interface EmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}

export function EmptyState({ title, description, actionLabel, onAction }: EmptyStateProps) {
  return (
    <div style={{ display: "grid", gap: "var(--space-3)", padding: "var(--space-6)", background: "var(--ui-card)", borderRadius: "var(--radius-md)", color: "var(--ui-text)", fontFamily: "var(--font-body)" }}>
      <h3 style={{ margin: "var(--space-1)", fontSize: "var(--type-h2-size)", fontWeight: "var(--type-h2-weight)", fontFamily: "var(--font-display)" }}>{title}</h3>
      <p style={{ margin: "var(--space-1)", fontSize: "var(--type-body-size)", color: "var(--ui-text-muted)" }}>{description}</p>
      {actionLabel && onAction && (
        <button type="button" onClick={onAction} className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)]" style={{ justifySelf: "start", padding: "var(--space-2) var(--space-3)", borderRadius: "var(--radius-sm)", color: "var(--ui-text)", fontSize: "var(--type-body-size)" }}>{actionLabel}</button>
      )}
    </div>
  );
}
