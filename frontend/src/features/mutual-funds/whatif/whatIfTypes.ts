// API decimals stay strings. No calculation or conversion belongs in these contracts.
export type WhatIfStep = "sell" | "replace" | "costs" | "assumptions" | "compare";
export type BlockedReason = "elss_lock_in" | "unknown_date" | "pledged" | "redemption_blocked" | "nav_2018_missing";
export interface SellIn { scheme_id: string; folio_id: string | null; by: "amount" | "units" | "pct"; value: string }
export interface BuyIn { scheme_id: string; pct: string }
export interface ExitLoadIn { scheme_id: string; pct: string; days: number }
export interface Overrides { exit_loads: ExitLoadIn[]; no_exit_load: string[]; exemption_used: string | null }
export interface WhatIfRequest {
  member_id: string; sells: SellIn[]; buys: BuyIn[]; keep_cagr: string | null; switch_cagr: string | null;
  horizon_years: number; overrides: Overrides; sale_date: string | null;
}
export interface SelectedLot {
  folio_id: string; purchase_date: string | null; units: string; cost: string; grandfathered_cost: string | null;
  value: string; long_term: boolean; load: string; load_ends_in: number | null; becomes_long_in: number | null;
}
export interface SellBlock { scheme_id: string; scheme_name: string; holding_value: string; folios: number; lots: SelectedLot[]; facts: string[]; nav_date?: string | null; nav?: string | null }
export interface BlockedOut { scheme_id: string; scheme_name: string; folio_id: string; lot_label: string; units: string; value: string; reason: BlockedReason; until: string | null; fix: string | null }
export interface NeedsInput { kind: "exit_load"; scheme_id: string; scheme_name: string }
export interface Withheld { reason: "slab_missing" | "exit_load_unknown" | "tax_rule_missing" | "recent_price_missing" | "exemption_unknown" | "history_incomplete"; text: string }
export interface UnavailableFund { scheme_id: string; scheme_name: string; member_id: string | null; text: string }
export type CostKey = "sale_value" | "exit_load" | "stt" | "long_tax" | "short_tax" | "slab_tax" | "surcharge" | "cess" | "tax_total" | "stamp_duty" | "reinvestable" | "total_costs" | "total_costs_pct";
export type CostLines = Record<CostKey, string | null> & { rules: Partial<Record<CostKey, string>> };
export interface SettingsUsed { exemption_used: string | null; exemption_source: "tax_and_gains" | "edited" | "unknown"; income_band_text: string; rates_as_on: string; rule_version: string }
export interface BuyAmount { scheme_id: string; name: string; plan_label: string; pct: string; amount: string }
export interface CompareRow { label: string; keep: string; switch: string; difference: string }
export interface CompareResult {
  rows: CompareRow[]; break_even_pct: string; break_even_exact: string; equal_returns_keep_ahead_by: string | null;
  difference_per_year_pct: string; grid: string[][]; grid_keep_axis: string[]; grid_switch_axis: string[]; projection: string[];
}
export interface WhatIfResult {
  stage: "lots" | "costs" | "compare"; lots: SellBlock[]; blocked: BlockedOut[]; needs_input: NeedsInput[]; withheld: Withheld | null;
  costs: CostLines | null; settings_used: SettingsUsed; buy_amounts: BuyAmount[]; result: CompareResult | null;
  facts: string[]; disclaimer: string; standard_line: string;
  unavailable_funds?: UnavailableFund[]; surcharge_notice?: string | null; warnings?: string[];
}
export interface FundSearchResult { scheme_id: string; name: string; plan_label: string }
export interface WhatIfDraft { memberId: string | null; sells: SellIn[]; buys: BuyIn[]; keepCagr: string; switchCagr: string; horizonYears: string; overrides: Overrides }
export interface SaveWhatIfBody { request: WhatIfRequest; as: "note"; my_view?: string }
export interface SavedWhatIfNote { note_id: string; link: string }
export interface WhatIfApi {
  runWhatIf: (body: WhatIfRequest, signal?: AbortSignal) => Promise<WhatIfResult>;
  searchFunds: (q: string, signal?: AbortSignal) => Promise<FundSearchResult[]>;
  saveWhatIfNote: (body: SaveWhatIfBody) => Promise<SavedWhatIfNote>;
}
// Fixture/host contracts for the subsequent UI task. Page owns effects; steps emit draft changes.
export interface WhatIfScreenData {
  step: WhatIfStep; member: { id: string; name: string } | null; members: { id: string; name: string }[];
  scope: "family" | string; draft: WhatIfDraft; request: WhatIfRequest; response: WhatIfResult;
}
export interface WhatIfStepProps extends WhatIfScreenData {
  onDraftChange: (draft: WhatIfDraft) => void; onNext?: () => void; onBack?: () => void;
}
export interface CompareStepProps extends WhatIfScreenData { onSaveJournal: () => void; onChangeAssumptions: () => void; onSaveReport?: () => void }
export interface AssumptionsStepProps extends WhatIfStepProps { onCompare: () => void }
export interface PickMemberProps { members: WhatIfScreenData["members"]; onPickMember: (id: string) => void }
export interface WhatIfPageProps extends WhatIfScreenData {
  status?: "ready" | "loading" | "error"; onRetry?: () => void;
  saveNote?: (body: SaveWhatIfBody) => Promise<SavedWhatIfNote>; navigate?: (link: string) => void; onSaveReport?: () => void;
}
