import { getAllocation } from "../features/home/api";
import type { HomeScopeArg } from "../features/home/types";

// Portfolio may not import another feature (its guard test), but the Investments table needs the same
// class allocation Home reads. The shell is an allowed shared path, so the one fetch is exposed here.
export function getInvestmentsAllocation(scope: HomeScopeArg, signal?: AbortSignal) {
  return getAllocation(scope, signal);
}
