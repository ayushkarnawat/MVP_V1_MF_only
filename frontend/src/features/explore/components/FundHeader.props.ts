import type { ReactNode } from "react";
import type { SummaryResponse } from "../types";
export interface FundHeaderProps {
  summary: SummaryResponse;
  held: boolean;
  onNote?: () => void;
  star?: ReactNode;
  compare?: ReactNode;
}
