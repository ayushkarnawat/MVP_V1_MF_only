import type { ListFundRow } from "../types";
// X2-14 has no column sort union; these are the packet's table columns.
export type ListSortKey = "name" | "ret_1y" | "ret_3y" | "ret_5y" | "size" | "cost" | "rank" | "score";
export interface RankedFundTableProps {
  rows: ListFundRow[]; total: number;
  sort: { key: ListSortKey; dir: "asc" | "desc" };
  onSort: (key: ListSortKey) => void;
  rankVisible: boolean; scoreVisible: boolean; showRank?: boolean;
  secondLine?: "amc" | "category"; categoryNames?: Record<string, string>;
  idPrefix: "ex-cat" | "ex-amc";
}
