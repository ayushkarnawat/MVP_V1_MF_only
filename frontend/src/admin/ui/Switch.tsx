import "./adminUi.css";

export interface SwitchProps {
  on: boolean;
  disabled?: boolean;
  label: string;
  onToggle: () => void;
  testId?: string;
}

export function Switch({
  on,
  disabled = false,
  label,
  onToggle,
  testId,
}: SwitchProps) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={on}
      aria-label={label}
      disabled={disabled}
      data-clickable=""
      data-effect="toggle-switch"
      data-testid={testId}
      className={`ufa-sw${on ? "" : " is-off"}`}
      onClick={() => {
        if (!disabled) onToggle();
      }}
    />
  );
}
