import { flagEnabled } from "../../lib/featureFlags";
import { useOptionalAuth } from "../auth/AuthContext";

// Outside an AuthProvider (isolated route tests) the flags are simply off.
export function useFeatureFlag(key: "gold" | "real_estate"): boolean {
  return flagEnabled(useOptionalAuth()?.me ?? null, key);
}
