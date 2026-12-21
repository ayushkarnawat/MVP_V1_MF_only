// Invented display values with the captured holdings route keys.
import type { HoldingRow, NotCountedFund, RealizedFund, SegregationBlock } from "../types";
import { classificationHoldings } from "./classification";
import wire from "./wire/holdings_debt.json";

export function debtSegregation(): SegregationBlock {
  return {
    date: "2020-04-24", original_cost: "250000.00", main_nav: "38.12", pocket_nav: "6.73",
    main_cost: "212486.06", pocket_cost: "37513.94", main_share_pct: "84.99442586399108",
    parent_scheme_id: "P5-FRANKLIN", approximate: false,
  };
}

export function debtHoldings(): HoldingRow[] {
  const rows: HoldingRow[] = classificationHoldings().map(row => ({
    ...wire.holdings[0], ...row, scheme_id: row.scheme_id.replace("CLASS-", "P5-"),
    household_member_id: "p5-member", household_member_name: "Asha",
    status: "held", maturity_date: null, maturity_approximate: false, segregation: null,
  }));
  rows[3] = { ...rows[3], maturity_date: "2029-04-30", maturity_approximate: true };
  rows[4] = { ...rows[4], maturity_date: "2027-03-12" };
  const base = {
    ...wire.holdings[0],
    household_member_id: "p5-member", household_member_name: "Asha", plan_type: "direct",
    plan_verified: true, units_held: "1000.000", average_nav: "212.48606",
    current_nav: "118.4500", current_nav_date: "2020-04-23", asset_class: "Debt",
    debt_type: "credit_risk", sebi_category: "Credit Risk Fund", realized_gain: "0.00", today_gain: null,
    maturity_date: null, maturity_approximate: false, segregation: null,
  } as const;
  return [...rows,
    { ...base, scheme_id: "P5-FRANKLIN", scheme_name: "Franklin India Short Term Income Plan",
      status: "wound_up", amount_invested: "212486.06", current_value: "118450.00",
      current_profit_total: "-94036.06", unrealized_gain: "-94036.06" },
    { ...base, scheme_id: "P5-POCKET", scheme_name: "Franklin India Short Term Income Plan (Segregated - 1)",
      status: "side_pocket", average_nav: "37.51394", current_nav: "38.2000",
      amount_invested: "37513.94", current_value: "38200.00", current_profit_total: "686.06",
      unrealized_gain: "686.06", segregation: debtSegregation() },
    { ...base, scheme_id: "P5-NO-PRICE", scheme_name: "Gamma FMP Series 144", status: "no_price",
      debt_type: "fixed_maturity", sebi_category: "Income", maturity_date: "2023-03-14",
      average_nav: "10.0000", current_nav: null, current_nav_date: "2023-03-14", nav_unavailable: true,
      amount_invested: "10000.00", current_value: null, current_profit_total: null, unrealized_gain: null },
  ];
}

export function debtClosedFunds(): RealizedFund[] {
  return [{
    scheme_id: "P5-CLOSED", scheme_name: "Gamma FMP Series 288", household_member_id: "p5-member",
    household_member_name: "Asha", plan_type: "direct", realized_gain: "61240.00", fully_sold: true,
    closed_reason: "matured", payout: "561240.00", gain: "61240.00", xirr: "0.0730",
  }];
}

export function debtNotCounted(): NotCountedFund[] {
  return [{ scheme_id: "P5-NO-PRICE", name: "Gamma FMP Series 144", last_nav_date: "2023-03-14",
    reason: "no_price" }];
}
