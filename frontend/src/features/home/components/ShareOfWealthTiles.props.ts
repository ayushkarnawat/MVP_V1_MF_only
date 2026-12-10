import type { AllocationResponse } from "../types";

export type AllocationGre = AllocationResponse & {
  by_source: Record<string, Record<string, string>>;
  tracked_wealth: string;
  footnotes: string[];
  rough_entry_count: number;
  performance_value: string;
  performance_excluded_value: string;
};

export interface ShareOfWealthTilesProps {
  data: AllocationGre;
}
