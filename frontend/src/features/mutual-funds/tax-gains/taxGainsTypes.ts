// Mirrors P2-b1 TaxReport/TaxGainsOut. All financial amounts, rates and bar percentages are decimal strings.
export type TaxScope = "family" | string;
export type EstimateKey = "ltcg_above_exemption" | "equity_stcg" | "slab_gains" | "surcharge" | "cess";
export interface EstimateLine { key: EstimateKey; amount: string | null; rate: string | null }
export interface MemberEstimate {
  member_id: string; buckets: Record<"equity_st" | "equity_lt" | "slab" | "other_lt", string>;
  exemption: string; exempt_used: string; lt_taxable: string; lines: EstimateLine[]; total: string | null;
  slab_missing: boolean; slab_gain_untaxed: string;
}
export interface LotLine {
  id: string; member_id: string; scheme_id: string; folio_id: string; fund: string; amc: string;
  bought: string | null; sold: string | null; units: string; cost: string | null; value: string;
  grandfathered: boolean; term: "LT" | "ST" | "unknown"; gain: string | null; long_term_on: string | null; rule_version: string;
}
export interface AmcGain { amc: string; long_term: string; short_term: string; lt_pct: string; st_pct: string }
export interface MemberTaxPart {
  member_id: string; name: string; estimate: MemberEstimate; realised: LotLine[]; unrealised: LotLine[]; unknown: LotLine[];
  income: { date: string; fund: string; amount: string; tds: string }[]; tds_total: string;
}
export interface TaxTiles {
  realised_st: string; realised_lt: string; lt_exempt: string; lt_taxable: string; estimated_tax: string | null;
  unrealised: string; unrealised_lt: string; unrealised_st: string; stcg_rate: string; ltcg_rate: string; cess_rate: string; exemption: string;
}
export interface TaxGainsResponse {
  tax_year: string; year_label: string; available_years: string[]; rule_version: string; rule_reviewed: boolean; parts: MemberTaxPart[];
  realised_st: string; realised_lt: string; lt_exempt: string; lt_taxable: string; estimated_tax: string | null;
  unrealised: string; unrealised_lt: string; unrealised_st: string; by_amc: AmcGain[]; slab_missing_names: string[];
  slab_missing: { member_id: string; name: string }[]; nav_date: string; statements_to: string; has_sales: boolean; tiles: TaxTiles;
}
export interface TaxGainsScreenData { data: TaxGainsResponse; scope: TaxScope; mfcentral: boolean; showCreateReportHint: boolean; status: "ready" | "loading" | "error" }
export interface TaxGainsPageProps extends TaxGainsScreenData { onRetry?: () => void; onCreateReport?: () => void }
export interface TaxGainsApi {
  getTaxGains: (scope: TaxScope, taxYear?: string) => Promise<TaxGainsResponse>;
  getTaxYears: () => Promise<string[]>;
}
export interface TaxYearBarProps { data: TaxGainsResponse; onYearChange: (year: string) => void; onCreateReport: () => void }
export interface TaxBannersProps extends TaxGainsScreenData { onFetchSinceInception?: (memberId: string) => void }
export interface TaxTilesProps { data: TaxGainsResponse }
export interface GainsByFundHouseProps { rows: AmcGain[] }
export interface EstimateCardProps { data: TaxGainsResponse }
export interface LotsTableProps { parts: MemberTaxPart[]; view: "realised" | "unrealised"; onViewChange: (view: "realised" | "unrealised") => void }
export interface NoSalesCardProps { taxYear: string; availableYears: string[]; onYearChange: (year: string) => void }
