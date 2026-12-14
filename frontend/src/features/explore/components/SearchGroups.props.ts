import type { SearchResult } from "../types";

export interface SearchGroupsProps {
  groups: SearchResult;
  onSelectFund: (id: string) => void;
}
