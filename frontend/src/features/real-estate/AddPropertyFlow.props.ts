import type { AreaUnit } from "../../lib/format";

export type PropertyTileType = "flat" | "house" | "plot" | "office";

export type ValuationSource =
  | "self"
  | "broker"
  | "valuation_report"
  | "rate_per_sqft"
  | "index_estimate_accepted";

export interface PropertyMember {
  id: string;
  name: string;
}

export interface PinOffice {
  office_name: string;
  office_type: string;
}

export interface PinLookupResult {
  offices: PinOffice[];
  district: string;
  state_code: string;
  index_geo_code?: string | null;
}

export interface EstimatePreviewItem {
  value: string;
  source_label: string;
  as_of: string;
  revised?: boolean;
  lower_confidence?: boolean;
  residential_index_guide?: boolean;
  disclaimer?: string;
}

export interface EstimatePreviewResult {
  estimate: EstimatePreviewItem | null;
}

export interface DuplicatePropertyItem {
  id: string;
  name: string;
  type: string;
  pin: string | null;
  invested: string;
}

export interface CapitalItemInput {
  kind: "renovation" | string;
  amount: string;
  flow_date: string;
}

export interface ValuationInput {
  value: string;
  as_of: string;
  source: ValuationSource | string;
}

export interface PropertyFormState {
  type?: PropertyTileType | string;
  pin?: string;
  purchase_price?: string;
  purchase_month?: string;
  locality?: string;
  name?: string;
  occupancy?: string;
  possession_status?: string;
  purchase_date?: string;
  stamp_duty?: string;
  capital_items?: CapitalItemInput[];
  area?: string;
  area_unit?: AreaUnit;
  buyer_kind?: "male" | "female" | "joint";
  area_kind?: "urban" | "rural" | "metro_cess";
  valuation?: ValuationInput;
  monthly_rent?: string;
  rented_since?: string;
  security_deposit?: string;
  maintenance_amount?: string;
  maintenance_frequency?: "monthly" | "annual";
  property_tax?: string;
  loan_provider?: string;
  loan_original_amount?: string;
  loan_start_date?: string;
  loan_rate?: string;
  loan_tenure_years?: string;
}

export interface AddPropertyFlowProps {
  asOf: string;
  member: PropertyMember;
  pinLookup: PinLookupResult | null;
  estimatePreview: EstimatePreviewResult | null;
  stampDutyEstimate: string | null;
  onChange?: (values: PropertyFormState) => void;
  onSave: (values: PropertyFormState) => void;
  onCancel: () => void;
  onUseExisting: (id: string) => void;
  initialStep?: 1 | 2 | 3;
  initialValues?: PropertyFormState;
  possibleDuplicates?: DuplicatePropertyItem[];
}

export interface PropertyBasicsStepProps {
  value: PropertyFormState;
  pinLookup: PinLookupResult | null;
  onChange: (next: PropertyFormState) => void;
  asOf?: string;
}

export interface CostValueStepProps {
  value: PropertyFormState;
  investedCost: string;
  estimatePreview: EstimatePreviewResult | null;
  stampDutyEstimate: string | null;
  stateName?: string;
  onChange: (next: PropertyFormState) => void;
}

export interface IncomeLoanStepProps {
  value: PropertyFormState;
  onChange: (next: PropertyFormState) => void;
  onSkip: () => void;
  onSave: () => void;
  onBack: () => void;
}

export interface DuplicatePropertyBannerProps {
  properties: DuplicatePropertyItem[];
  onSame: (id: string) => void;
  onAddAnother: () => void;
}

export interface WorthAboutTodayFieldProps {
  value: string;
  onChange: (value: string) => void;
  purchaseYear?: string;
}
