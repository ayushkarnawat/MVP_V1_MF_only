import type { ScreenerResult } from "../types";
import type { SortState } from "./SortableTable";
export type ScreenerTableProps = {
  rows: ScreenerResult["rows"];
  sort: SortState;
  onSort: (next: SortState) => void;
  showRisk: boolean;
  showScore: boolean;
};
