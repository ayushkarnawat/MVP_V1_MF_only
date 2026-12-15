import { useId } from "react";
import "./adminUi.css";

export interface ReasonFieldProps {
  value: string;
  onChange: (value: string) => void;
  label?: string;
  requiredLabel?: string;
  hint?: string;
  placeholder?: string;
  error?: string | null;
  disabled?: boolean;
  testId?: string;
}

export function ReasonField({
  value,
  onChange,
  label = "Reason for this change",
  requiredLabel = "Required",
  hint = "Saved in the audit log with your name, the time, and the value before and after.",
  placeholder,
  error,
  disabled,
  testId,
}: ReasonFieldProps) {
  const inputId = useId();
  const hintId = useId();

  return (
    <div>
      <div className="ufa-lbl-row">
        <label htmlFor={inputId} className="ufa-lbl">
          {label}
        </label>
        <span className="ufa-chip ufa-chip-neg ufa-req-chip">{requiredLabel}</span>
      </div>
      <textarea
        id={inputId}
        required
        disabled={disabled}
        aria-describedby={hintId}
        aria-invalid={error ? true : undefined}
        className={`ufa-inp ufa-reason-ta${error ? " is-err" : ""}`}
        value={value}
        placeholder={placeholder}
        data-testid={testId}
        onChange={(event) => onChange(event.target.value)}
      />
      <div id={hintId} className="ufa-hint">
        {hint}
      </div>
      {error ? (
        <div role="alert" className="ufa-hint ufa-hint-err">
          {error}
        </div>
      ) : null}
    </div>
  );
}
