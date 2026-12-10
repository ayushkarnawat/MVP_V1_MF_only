export type ValuationSource =
  | "purchase" | "self" | "broker" | "valuation_report" | "ready_reckoner"
  | "index_estimate" | "index_estimate_accepted" | "rate_per_sqft" | "jeweller_quote" | "manual_override";

export interface SourceBadgeProps { source: ValuationSource }
