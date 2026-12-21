import type { CalcInput, CalcSeriesResult } from "../types";
export interface CalculatorCardProps {
  series: CalcSeriesResult;
  initial?: Partial<CalcInput>;
  onShare?: () => void;
  onSaveToJournal?: () => void;
  onTryWhatIf?: () => void;
}
