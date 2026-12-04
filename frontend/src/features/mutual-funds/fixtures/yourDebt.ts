import type { DebtCreditFundRow, DebtLookThrough } from "../types";

// Invented AL mockup values; provisional Task 6 plan shape, not a captured route response.
const sample: DebtLookThrough = {
  by_type: [
    { key: "overnight_liquid", label: "Overnight & liquid", value: "1420000", percentage: "33", funds: [
      { scheme_id: "00000000-0000-4000-8000-000000000001", scheme_name: "Beacon Liquid", value: "700000", percentage: "49.30" },
      { scheme_id: "00000000-0000-4000-8000-000000000002", scheme_name: "Elm Overnight", value: "400000", percentage: "28.17" },
      { scheme_id: "00000000-0000-4000-8000-000000000003", scheme_name: "Fern Liquid", value: "320000", percentage: "22.53" },
    ] },
    { key: "money_market", label: "Money market", value: "510000", percentage: "12", funds: [
      { scheme_id: "00000000-0000-4000-8000-000000000004", scheme_name: "Grove Money Market", value: "510000", percentage: "100" },
    ] },
    { key: "short_term", label: "Short term", value: "860000", percentage: "20", funds: [
      { scheme_id: "00000000-0000-4000-8000-000000000005", scheme_name: "Delta Short Term", value: "860000", percentage: "100" },
    ] },
    { key: "medium_long", label: "Medium & long", value: "840000", percentage: "19", funds: [
      { scheme_id: "00000000-0000-4000-8000-000000000006", scheme_name: "Alpha Corporate Bond", value: "600000", percentage: "71.43" },
      { scheme_id: "00000000-0000-4000-8000-000000000007", scheme_name: "Harbor FMP", value: "240000", percentage: "28.57" },
    ] },
    { key: "target_maturity", label: "Target maturity", value: "500000", percentage: "12", funds: [
      { scheme_id: "00000000-0000-4000-8000-000000000008", scheme_name: "Iris Target Maturity", value: "500000", percentage: "100" },
    ] },
    { key: "government", label: "Government", value: "170000", percentage: "4", funds: [
      { scheme_id: "00000000-0000-4000-8000-000000000009", scheme_name: "Juniper Gilt", value: "170000", percentage: "100" },
    ] },
  ],
  by_rating: [
    { key: "sovereign", label: "Sovereign", percentage: "31" },
    { key: "aaa_a1plus", label: "AAA & A1+", percentage: "57" },
    { key: "aa", label: "AA", percentage: "7" },
    { key: "a_and_below", label: "A & below", percentage: "1" },
    { key: "cash", label: "Cash & TREPS", percentage: "4" },
  ],
  weighted_ytm: "7.02",
  weighted_modified_duration: "1.9",
  rate_shock_1pct: "-81700",
  coverage: { funds_total: 9, funds_looked_through: 8 },
};
export const yourDebt = (): DebtLookThrough => structuredClone(sample);

// Separate AL/04 display sample: Task 6 does not specify per-fund credit exposures.
// AL/04's drill numbers do not reconcile to AL/02's aggregate; do not treat this as wire data.
export const yourDebtCreditFunds = (): DebtCreditFundRow[] => [
  { scheme_name: "Alpha Corporate Bond", debt_type: "Medium & long", aa_or_lower_value: "84300", share_of_fund: "11" },
  { scheme_name: "Crest Credit Risk", debt_type: "Credit risk", aa_or_lower_value: "162900", share_of_fund: "58" },
  { scheme_name: "Delta Short Term", debt_type: "Short term", aa_or_lower_value: "41200", share_of_fund: "6" },
];
