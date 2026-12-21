import { adminFetch } from "../../lib/adminApi";
import type { FlagChangeBody, FlagRow } from "../../lib/adminModulesTypes";
export interface FlagProposal extends FlagChangeBody { key: string; environment: "local" | "staging" | "production"; allow_list: string[] }
export function fetchFlags(): Promise<FlagRow[]> { return adminFetch("/flags"); }
export function proposeFlag(body: FlagProposal): Promise<{ id: number }> { return adminFetch("/flags", { method: "POST", body: JSON.stringify(body) }); }
