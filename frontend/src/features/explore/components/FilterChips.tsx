export type FilterChipsProps = {
  options: readonly { value: string; label: string }[];
  value: readonly string[]; onChange: (next: string[]) => void;
  ariaLabel: string; exclusive?: boolean;
};

export function FilterChips({ options, value, onChange, ariaLabel, exclusive }: FilterChipsProps) {
  function toggle(selected: string) {
    if (exclusive) {
      if (!value.includes(selected)) onChange([selected]);
      return;
    }
    const next = value.includes(selected) ? value.filter(item => item !== selected) : [...value, selected];
    onChange(options.filter(option => next.includes(option.value)).map(option => option.value));
  }
  return (
    <div role="group" aria-label={ariaLabel} data-testid="ex-chips" style={{ display: "flex", flexWrap: "wrap", gap: "var(--space-2)", fontFamily: "var(--font-body)", fontSize: "var(--type-body-size)" }}>
      {options.map(option => (
        <button key={option.value} type="button" aria-pressed={value.includes(option.value)} data-testid={`ex-chip-${option.value}`} onClick={() => toggle(option.value)}
          className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)]"
          style={{ padding: "var(--space-2) var(--space-3)", borderRadius: "var(--radius-sm)", color: "var(--ui-text)", background: value.includes(option.value) ? "var(--ui-divider)" : "var(--ui-card)", fontWeight: "var(--type-body-medium-weight)" }}>
          {option.label}
        </button>
      ))}
    </div>
  );
}
