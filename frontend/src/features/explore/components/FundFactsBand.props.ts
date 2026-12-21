import type { OverviewGlance, OverviewResult } from "../types";
export interface FundFactsBandProps { facts: OverviewResult["facts"]; asOf: string; glance?: OverviewGlance; }
