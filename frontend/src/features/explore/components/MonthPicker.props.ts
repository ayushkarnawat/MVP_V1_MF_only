import type { MonthRef } from "../types";

export interface MonthPickerProps {
  months: readonly MonthRef[];
  value: string;
  onChange: (month: string) => void;
  label?: string;
}
