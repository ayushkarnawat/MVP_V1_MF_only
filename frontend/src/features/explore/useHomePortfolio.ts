import type { HomePortfolio } from "./types";
import { useExploreSection } from "./useExploreSection";

export function useHomePortfolio(scope = "family") {
  return useExploreSection<HomePortfolio>(`/explore/home/portfolio?${new URLSearchParams({ scope })}`);
}
