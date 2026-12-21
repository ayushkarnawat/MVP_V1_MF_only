import type { ScreenerFilterValues } from "../screenerFilters";
export type AppliedFiltersProps = {
  values: ScreenerFilterValues;
  categories: readonly { value: string; label: string }[];
  amcs: readonly { value: string; label: string }[];
  total: number | null;
  onChange: (next: ScreenerFilterValues) => void;
};
