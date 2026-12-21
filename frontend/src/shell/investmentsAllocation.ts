import { useFeatureFlag } from "../features/assets-shared/useFeatureFlag";
import { getAllocation } from "../features/home/api";
import type { HomeScopeArg } from "../features/home/types";

// Portfolio may not import another feature (its guard test), but the Investments table needs the same
// class allocation Home reads. The shell is an allowed shared path, so the one fetch is exposed here.
export function getInvestmentsAllocation(scope: HomeScopeArg, signal?: AbortSignal) {
  return getAllocation(scope, signal);
}

// Gold and Real Estate rows are the only reason the Investments table reads class allocation, so an
// MF-only user (both flags off) must not trigger the extra home/allocation call.
export function useAssetClassesEnabled(): boolean {
  const gold = useFeatureFlag("gold");
  const realEstate = useFeatureFlag("real_estate");
  return gold || realEstate;
}
