import type { CategoryFundList, SchemeDetails } from "../types";
import { useExploreSection } from "../useExploreSection";
import { InSimpleWords } from "./InSimpleWords";

export interface OverviewSimpleWordsProps {
  schemeId: string;
  /** The scheme's category as the summary gives it; the category list route accepts it as its key. */
  category: string;
}

/**
 * Wires "In simple words" (owner decision Q1, 8 Dec): the category explainer's approved `invests`
 * sentence plus the scheme's own `objective` from scheme-details. Each source is optional; while
 * one is loading or has failed its sentence is simply absent, and with neither the block draws nothing.
 */
export function OverviewSimpleWords({ schemeId, category }: OverviewSimpleWordsProps) {
  const details = useExploreSection<SchemeDetails>(`/explore/funds/${encodeURIComponent(schemeId)}/scheme-details`);
  // No endpoint serves one explainer alone; the category's fund list carries it (one cached page).
  const list = useExploreSection<CategoryFundList>(`/explore/categories/${encodeURIComponent(category)}/funds`);

  const facts = details.data?.facts;
  const objective = facts?.status === "ready" && facts.objective.state === "known" ? facts.objective.value : null;
  const invests = list.data?.explainer?.invests ?? null;

  return <InSimpleWords invests={invests} objective={objective} />;
}
