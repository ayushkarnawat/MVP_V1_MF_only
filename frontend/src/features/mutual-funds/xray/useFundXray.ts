import { useScope } from "../../../shell/scope/ScopeContext";
import { getFundXray } from "../api";
import { useMfSection } from "../data/useMfDashboard";
import type { Load } from "../types";
import type { FundXray } from "./xrayTypes";

export function useFundXray(): Load<FundXray> {
  const { viewMode, memberId, userId } = useScope();
  return useMfSection(signal => getFundXray({ viewMode, memberId }, signal), [viewMode, memberId, userId]);
}
