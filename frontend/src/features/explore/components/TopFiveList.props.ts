import type { CategorySummary, ExploreMeasure } from "../types";
export interface TopFiveListProps {
  category: CategorySummary; measure: ExploreMeasure; onMeasure: (measure: ExploreMeasure) => void; asOf: string | null;
}
