import type { CategorySummary } from "../types";
export interface CategoryCardProps {
  category: CategorySummary; selected: boolean; onSelect: (key: string) => void; heldCount?: number;
}
