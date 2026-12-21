export interface Loan {
  amount: string;
  emi: string;
  rate: string;
  months: number;
  first_emi_date: string;
  borrower_share_pct: string | null;
  outstanding: string;
  as_on: string;
  source: string;
  source_label: string;
  ltv: string;
}

export interface LoanSolveValues {
  amount: string;
  emi: string;
  rate: string;
  months: number;
}

export interface LoanSolveInitialValue {
  amount: string;
  emi: string;
  rate: string;
  months: number | null;
}

export interface RentItem {
  kind: string;
  amount: string;
  from_date: string;
  to_date: string | null;
  frequency: string;
  deposit: string;
  escalation_pct: string;
  renewal_months: number;
  vacancy_months_per_year: number;
}

export interface RentData {
  as_of: string;
  items: RentItem[];
  annual_rent: string;
  annual_net_rent: string;
  gross_yield: string;
  yield_on_cost: string;
  net_yield: string;
  total_return_with_rent_pct?: string | null;
}

export interface Owner {
  member_id: string | null;
  name: string | null;
  share_pct: string;
  relation: string | null;
}

export interface BorrowerShare {
  member_id: string | null;
  share_pct: string;
}
