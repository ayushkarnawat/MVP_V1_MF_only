import type { ReactNode } from "react";
import type { OverviewResult, SummaryResponse } from "../types";
export interface OverviewTabProps {
  summary: SummaryResponse;
  overview: OverviewResult;
  fitSlot: ReactNode;
  calcSlot: ReactNode;
}
