import type { ReactNode } from "react";
import { AnalyticsCategoryPrint, AnalyticsCostPrint, AnalyticsRankingPrint } from "./analytics/AnalyticsSections";

// Only this group's entries replace placeholders in the shared registry.
export const analyticsPrintSections: Record<string, () => ReactNode> = {
  // Fund scores print as the separate last page of the Analytics PDF (print/FundScoresPage.tsx), not in this tab flow.
  "analytics-scores": () => null,
  "analytics-cost": () => <AnalyticsCostPrint />,
  "analytics-category": () => <AnalyticsCategoryPrint />,
  "analytics-ranking": () => <AnalyticsRankingPrint />,
};
