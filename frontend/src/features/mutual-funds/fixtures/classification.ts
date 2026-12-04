// P0 mockup data (HT:2, AL:2 and AL:3), not real route samples. Replace when wire samples arrive.
import type { AssetAllocationSummary, AssetAllocationVariant, HoldingRow } from "../types";

const base = {
  household_member_id: "m1", household_member_name: "Asha", plan_type: "direct",
  plan_verified: true, units_held: "1000.000", average_nav: "10.0000",
  current_nav: null, realized_gain: "0.00", today_gain: null,
  class_source: "category", low_confidence: false,
} as const;

export function classificationHoldings(): HoldingRow[] {
  return [
    { ...base, scheme_id: "CLASS-BEACON", scheme_name: "Beacon Liquid Fund", amc_name: "Beacon Mutual Fund",
      asset_class: "Debt", debt_type: "overnight_liquid", sebi_category: "Liquid Fund",
      amount_invested: "1200000.00", current_value: "1240215.00", current_profit_total: "40215.00", unrealized_gain: "40215.00" },
    { ...base, scheme_id: "CLASS-ALPHA", scheme_name: "Alpha Corporate Bond Fund", amc_name: "Alpha Mutual Fund",
      asset_class: "Debt", debt_type: "medium_long", sebi_category: "Corporate Bond Fund",
      amount_invested: "750000.00", current_value: "842610.00", current_profit_total: "92610.00", unrealized_gain: "92610.00" },
    { ...base, scheme_id: "CLASS-ECHO", scheme_name: "Echo Equity Savings Fund", amc_name: "Echo Mutual Fund",
      asset_class: "Hybrid", debt_type: null, sebi_category: "Equity Savings",
      amount_invested: "850000.00", current_value: "981400.00", current_profit_total: "131400.00", unrealized_gain: "131400.00" },
    { ...base, scheme_id: "CLASS-DELTA", scheme_name: "Delta CRISIL-IBX Gilt Apr 2029 Index Fund", amc_name: "Delta Mutual Fund",
      asset_class: "Debt", debt_type: "target_maturity", sebi_category: "Other Scheme - Index Funds", class_source: "name",
      amount_invested: "450000.00", current_value: "502300.00", current_profit_total: "52300.00", unrealized_gain: "52300.00" },
    { ...base, scheme_id: "CLASS-GAMMA", scheme_name: "Gamma FMP Series 312 (1,100 days)", amc_name: "Gamma Mutual Fund",
      asset_class: "Debt", debt_type: "fixed_maturity", sebi_category: "Income", class_source: "name", low_confidence: true,
      amount_invested: "400000.00", current_value: "461880.00", current_profit_total: "61880.00", unrealized_gain: "61880.00" },
  ];
}

export function classificationAllocation(): AssetAllocationSummary {
  const capAllocation = {
    buckets: [], other: { non_equity_value: "1000000.00", unclassified_equity_value: "0.00",
      non_equity_rows: [], unclassified_equity_rows: [], non_equity_count: 0, unclassified_equity_count: 0 },
    total_portfolio_value: "1000000.00", total_equity_value: "0.00",
    nav_as_of: "2026-11-28", holdings_as_of: "2026-10-31", classification_as_of: null,
    coverage: { covered_value_pct: "100.00", not_published_yet: [], not_available_from_amc: [], missing_value_schemes: [], funds: [] },
    hide_headlines: false, excluded_share: "0.00",
  };
  const asDisclosed: AssetAllocationVariant = {
    classes: [
      { key: "equity", value: "580000.00", percentage: "58.00" },
      { key: "debt", value: "350000.00", percentage: "35.00" },
      { key: "gold", value: "30000.00", percentage: "3.00" },
      { key: "real_estate", value: "0.00", percentage: "0.00" },
      { key: "others", value: "40000.00", percentage: "4.00" },
    ],
    equity_outer: [], cap_allocation: capAllocation,
  };
  const asCash: AssetAllocationVariant = {
    classes: [
      { key: "equity", value: "550000.00", percentage: "55.00" },
      { key: "debt", value: "350000.00", percentage: "35.00" },
      { key: "arbitrage", value: "50000.00", percentage: "5.00" },
      { key: "gold", value: "30000.00", percentage: "3.00" },
      { key: "real_estate", value: "0.00", percentage: "0.00" },
      { key: "others", value: "20000.00", percentage: "2.00" },
    ],
    equity_outer: [], cap_allocation: structuredClone(capAllocation),
  };
  return {
    as_disclosed: asDisclosed, arbitrage_as_cash: asCash,
    total_portfolio_value: "1000000.00", covered_value: "1000000.00",
    nav_as_of: "2026-11-28", holdings_as_of: "2026-10-31", coverage: structuredClone(capAllocation.coverage),
    hide_headlines: false, excluded_share: "0.00",
    arbitrage_funds: [{ scheme_id: "CLASS-ARBITRAGE", scheme_name: "Beacon Arbitrage Fund" }],
  };
}
