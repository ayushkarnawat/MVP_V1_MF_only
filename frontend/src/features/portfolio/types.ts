import type { XirrCaution } from "../../lib/xirrDisplay";

// Contract file for the Portfolio page. Orchestrator-owned: mirrors the pydantic models in
// backend/app/services/dashboard/portfolio_schemas.py (and the Home envelope in app/services/home/schemas.py).
// Every amount and percentage is a plain decimal string, every date is ISO text. The golden JSON responses in
// ./fixtures are the real backend output; fixtures.test.ts fails if a backend field moves.

export interface MissingFund {
  scheme_id: string;
  name: string;
}

export interface MemberOut {
  id: string;
  name: string;
  has_data: boolean;
}

export interface Envelope {
  scope: "aggregate" | "member";
  member_id: string | null;
  nav_as_of: string | null;
  partial: boolean;
  missing_funds: MissingFund[];
  computed_at: string;
}

// Shared by the three XIRR contracts without importing across features.
declare global {
  type XirrBasis = "annualised" | "since_purchase";
}

export interface XirrDisclaimerOut {
  alt_xirr: string | null;
  opening_cost_share: string;
}

export interface InstrumentBucket {
  label: string;
  status: "live" | "coming_soon";
  current_value: string | null;
  percentage: string | null;
  invested: string | null;
  gain_loss: string | null;
  /** A decimal fraction ("0.3489" is 34.89 percent), not a percentage. */
  xirr: string | null;
}

export interface PortfolioAllocationResponse extends Envelope {
  members: MemberOut[] | null;
  buckets: InstrumentBucket[];
}

export interface MemberTotal {
  id: string;
  value: string;
}

export interface PortfolioSummaryResponse extends Envelope {
  members: MemberOut[] | null;
  member_totals?: MemberTotal[] | null;
  total_value: string;
  total_invested: string;
  unrealized_gain: string;
  unrealized_pct: string | null;
  realized_gain: string;
  today_gain: string;
  today_pct: string | null;
  previous_nav_date: string | null;
  /** Decimal fractions, like InstrumentBucket.xirr. */
  lifetime_xirr: string | null;
  current_holdings_xirr: string | null;
  xirr_as_of?: string | null;
  lifetime_xirr_basis?: XirrBasis | null;
  lifetime_xirr_caution?: XirrCaution | null;
  current_holdings_xirr_basis?: XirrBasis | null;
  current_holdings_xirr_caution?: XirrCaution | null;
  lifetime_since_purchase?: string | null;
  current_holdings_since_purchase?: string | null;
  lifetime_xirr_disclaimer: XirrDisclaimerOut | null;
  current_holdings_xirr_disclaimer: XirrDisclaimerOut | null;
  has_opening_lot?: boolean;
}

export interface ValuePoint {
  date: string;
  value: string;
}

export interface PortfolioValueSeriesResponse extends Envelope {
  members: MemberOut[] | null;
  days: number;
  start: string;
  end: string;
  empty: boolean;
  points: ValuePoint[];
}

export type PortfolioSectionName = "portfolio-summary" | "portfolio-allocation" | "portfolio-value-series" | "portfolio-insights";

export interface PortfolioScopeArg {
  viewMode: "aggregate" | "member";
  memberId: string | null;
}

/** One row of the Family Members card: a household member and the total value of that member's portfolio. */
export interface MemberValue {
  id: string;
  name: string;
  value: string;
}

// Quick Insights (GET .../portfolio-insights). Mirrors backend/app/services/dashboard/portfolio_insights_schemas.py as
// specified in Docs/orchestration/ui-redesign-QI-quick-insights-backend-handoff.md (the route is built later; until
// then ./fixtures/insights holds SPEC fixtures, see FIXTURE_STATUS there). Money and percentages are decimal strings;
// a percentage is a real percentage here ("14.8478" is 14.8478 percent), unlike the XIRR fractions above.

export interface LargestHolding {
  scheme_id: string;
  fund_name: string;
  amc_name: string;
  value: string;
  pct_of_portfolio: string;
}

export interface FundSpread {
  fund_count: number;
  amc_count: number;
}

export interface PlanSplitEntry {
  value: string;
  pct: string;
}

export interface PlanSplit {
  direct: PlanSplitEntry;
  regular: PlanSplitEntry;
  unclassified: PlanSplitEntry;
}

export interface LargestAmc {
  amc_name: string;
  value: string;
  pct_of_portfolio: string;
  fund_count: number;
}

export interface SipInsight {
  active_count: number;
  monthly_total: string;
}

export interface PortfolioInsights {
  largest_holding: LargestHolding | null;
  spread: FundSpread;
  plan_split: PlanSplit | null;
  largest_amc: LargestAmc | null;
  sips: SipInsight;
}

export interface PortfolioInsightsResponse extends Envelope {
  members: MemberOut[] | null;
  total_value: string;
  empty: boolean;
  empty_reason: "no_holdings" | "no_prices" | null;
  insights: PortfolioInsights;
}
