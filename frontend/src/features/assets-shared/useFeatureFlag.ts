import { flagEnabled } from "../../lib/featureFlags";
import { useAuth } from "../auth/AuthContext";

export function useFeatureFlag(key: "gold" | "real_estate"): boolean {
  return flagEnabled(useAuth().me, key);
}
