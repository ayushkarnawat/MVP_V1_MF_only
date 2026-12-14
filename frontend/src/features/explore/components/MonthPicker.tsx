import { useId } from "react";
import { exploreMonthPickerCopy } from "../exploreCopy";
import type { MonthPickerProps } from "./MonthPicker.props";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function monthLabel(iso: string): string {
  return `${MONTHS[Number(iso.slice(5, 7)) - 1]} ${iso.slice(0, 4)}`;
}

export function MonthPicker({ months, value, onChange, label = exploreMonthPickerCopy.label }: MonthPickerProps) {
  const id = useId();
  return (
    <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)", fontFamily: "var(--font-body)", fontSize: "var(--type-body-size)", color: "var(--ui-text)" }}>
      <label htmlFor={id}>{label}</label>
      <select id={id} data-testid="ex-month-picker" value={value} onChange={event => onChange(event.currentTarget.value)}
        className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
        style={{ padding: "var(--space-2) var(--space-3)", borderRadius: "var(--radius-sm)", background: "var(--ui-card)", color: "var(--ui-text)", font: "inherit" }}>
        {months.map(month => (
          <option key={month.month} value={month.month} disabled={!month.held}>
            {month.held || month.reason === null ? monthLabel(month.month) : exploreMonthPickerCopy.notHeld(monthLabel(month.month), month.reason)}
          </option>
        ))}
      </select>
    </div>
  );
}
