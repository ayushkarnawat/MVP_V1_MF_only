// Frozen API contracts A to D for the 16 Dec QA fixes. Mirrors backend/app/schemas/qa_fixes.py. Do not rename.
export type NotScoredReason =
  | 'debt' | 'liquid' | 'arbitrage' | 'index' | 'sectoral_thematic' | 'hybrid' | 'solution_oriented'
  | 'fund_of_funds' | 'history_under_3_years' | 'small_group' | 'plan_unknown' | 'data_missing'

export const PERMANENT_REASONS: readonly NotScoredReason[] = [
  'debt', 'liquid', 'arbitrage', 'index', 'sectoral_thematic', 'hybrid', 'solution_oriented', 'fund_of_funds',
]

export interface ScoreCardPart { key: string; label: string; weight_pct: number; value: number | null; available: boolean }
export interface ContractAScoreCard {
  scheme_id: number; score: number | null; band: string | null; rank: number | null; group_size: number | null
  category: string | null; plan: 'direct' | 'regular' | null; as_of: string | null
  parts: ScoreCardPart[]; not_scored_reason: NotScoredReason | null; show_disclaimer: boolean
}

export interface WealthClass { key: 'mutual_funds' | 'gold' | 'real_estate_net'; value_rupees: number; share_pct: number; tracked: boolean }
export interface ContractBWealth {
  total_rupees: number
  classes: WealthClass[]
  untracked: ('direct_stocks' | 'fds_bonds' | 'us_stocks')[]
  market_change: { amount_rupees: number; pct: number; basis: 'market_priced_assets' }
}

export interface ContactSuggestion { id: string; name: string | null; name_source: 'amfi' | 'sebi' | 'static' | null; arn: string | null; detail: string }
export interface ContactGroup { key: 'distributors' | 'houses' | 'regulators'; items: ContactSuggestion[] }
export interface ContractCContacts { groups: ContactGroup[] }

export interface GoldSameMoney {
  direction: 'up' | 'down' | 'flat'; amount_rupees: number; rate_change_pct: number
  rate_direction: 'up' | 'down' | 'flat'; history_days: number; history_since: string; one_year_pct: number | null
}
export interface GoldHoldingRow { id: number; name: string; xirr_hint: 'needs_year' | null; making_charge_pct: number | null }
export interface StampDutyResponse {
  status: 'ok' | 'no_rules' | 'needs_input'; duty_rupees: number | null; registration_rupees: number | null
  source: { name: string; as_of: string } | null
}
export interface ContractDGoldStamp {
  same_money: GoldSameMoney; holdings: GoldHoldingRow[]
  stamp_duty_request: { state: string; city: string; value_rupees: number; buyer_kind: string | null; purchase_date: string | null }
  stamp_duty: StampDutyResponse
}
