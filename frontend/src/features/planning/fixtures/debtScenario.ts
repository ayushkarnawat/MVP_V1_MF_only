// PROVISIONAL: existing route golden plus P4 plan/mockup fields, not a captured debt response.
import type { DebtScenarioRow } from "@/lib/debtScenarioTypes";
import type { ScenarioResult } from "../types";
import { fixture } from "./index";

export const DEBT_SCENARIO_FIXTURE_STATUS = "PROVISIONAL_PLAN_SHAPES";

const ROWS: DebtScenarioRow[] = [
  { scheme_id: "00000000-0000-4000-8000-000000000001", name: "Beacon Liquid Fund", debt_type: "overnight_liquid", modified_duration: "0.16", value: "1240000.00", move_pct: "-0.2", move_rupees: "-1980.00", basis: "duration" },
  { scheme_id: "00000000-0000-4000-8000-000000000002", name: "Alpha Corporate Bond", debt_type: "medium_long", modified_duration: "3.10", value: "843000.00", move_pct: "-3.1", move_rupees: "-26120.00", basis: "duration" },
  { scheme_id: "00000000-0000-4000-8000-000000000003", name: "Delta IBX Gilt Apr 2029", debt_type: "target_maturity", modified_duration: "2.05", value: "502000.00", move_pct: "-2.1", move_rupees: "-10300.00", basis: "duration" },
  { scheme_id: "00000000-0000-4000-8000-000000000004", name: "Gamma FMP 312", debt_type: "fixed_maturity", modified_duration: "0.29", value: "462000.00", move_pct: "-0.3", move_rupees: "-1340.00", basis: "duration" },
  { scheme_id: "00000000-0000-4000-8000-000000000005", name: "Crest Credit Risk", debt_type: "credit_risk", modified_duration: "2.40", value: "281000.00", move_pct: "-2.4", move_rupees: "-6740.00", basis: "duration" },
  { scheme_id: "00000000-0000-4000-8000-000000000006", name: "Echo Equity Savings (debt part)", debt_type: "hybrid", modified_duration: "1.80", value: "327000.00", move_pct: "-1.8", move_rupees: "-5890.00", basis: "duration" },
  { scheme_id: "00000000-0000-4000-8000-000000000007", name: "Zeta Gilt Fund and 2 others", debt_type: "government", modified_duration: "4.55", value: "645000.00", move_pct: "-4.5", move_rupees: "-29320.00", basis: "duration" },
];

export function debtScenario(): ScenarioResult {
  const base = fixture<ScenarioResult>("results_family_standard");
  return {
    ...base,
    scenario: {
      ...base.scenario, scenario_id: "00000000-0000-4000-8000-000000000101",
      name: "Hypothetical: Rate shock", scenario_type: "HYPOTHETICAL",
      start_date: null, end_date: null, is_ongoing: false, has_phases: false,
      had_redemption_freeze_schemes: null,
    },
    portfolio_impact_pct: "-1.9", rupee_impact: "-81700.00", covered_value: "4300000.00",
    total_value: "4300000.00", no_data_funds: 0, benchmarks: [], phases: [],
    by_fund: [], by_member: [], by_asset_class: [], assumptions_not_set: false,
    hypothetical_assumptions: [], rate_change_pp: "1", debt_rows: structuredClone(ROWS),
    // Mockup display totals are rounded; these are display fixtures, not financial goldens.
    debt_total: { value: "4300000.00", modified_duration: "1.9", move_pct: "-1.9", move_rupees: "-81700.00" },
    credit_rows: [
      { rating_bucket: "aaa_sovereign", label: "AAA & sovereign", spread_pp: "0.25", move_rupees: "-13900.00" },
      { rating_bucket: "aa", label: "AA", spread_pp: "1.0", move_rupees: "-6200.00" },
      { rating_bucket: "a_below", label: "A & below", spread_pp: "3.0", move_rupees: "-2100.00" },
    ],
  };
}

export function noDurationScenario(): ScenarioResult {
  const result = debtScenario();
  result.debt_rows![1] = { ...result.debt_rows![1], modified_duration: null,
    move_pct: "-4.0", move_rupees: "-33720.00", basis: "assumption_no_duration" };
  result.debt_total = { value: "4300000.00", modified_duration: null, move_pct: "-2.08", move_rupees: "-89300.00" };
  return result;
}

export function noApprovedDebtScenario(): ScenarioResult {
  return {
    ...debtScenario(), rate_change_pp: null, debt_rows: [], debt_total: null, credit_rows: [],
    hypothetical_assumptions: [{ asset_class: "Debt-long", assumed_pct_change: "-4.00",
      assumption_note: "Existing bucket assumption for this fixture." }],
  };
}

export function debtCrisisScenario(): ScenarioResult {
  const base = fixture<ScenarioResult>("results_family_standard");
  return {
    ...base,
    scenario: { ...base.scenario, name: "Crisis: IL&FS, Aug–Nov 2018",
      start_date: "2018-08-01", end_date: "2018-11-30", scenario_type: "CRASH",
      is_ongoing: false, has_phases: false, had_redemption_freeze_schemes: null },
    by_fund: [
      { scheme_id: ROWS[1].scheme_id, scheme_name: ROWS[1].name, pct: "1.4",
        is_proxied: false, proxy_basis: null, is_frozen: false, basis: "own_nav", basis_label: "This fund's own NAV" },
      { scheme_id: ROWS[4].scheme_id, scheme_name: ROWS[4].name, pct: "-3.8",
        is_proxied: false, proxy_basis: null, is_frozen: false, basis: "own_nav", basis_label: "This fund's own NAV" },
      { scheme_id: ROWS[2].scheme_id, scheme_name: ROWS[2].name, pct: "2.2",
        is_proxied: true, proxy_basis: "category_median", is_frozen: false,
        basis: "category_median", basis_label: "Fund launched 2023 · Gilt peer median stand-in" },
    ],
    by_member: [],
  };
}
