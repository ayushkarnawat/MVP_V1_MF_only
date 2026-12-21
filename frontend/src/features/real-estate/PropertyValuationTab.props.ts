export interface ValuationEntry {
  value: string;
  as_of: string;
  source: string;
  note: string | null;
}

export interface PropertyValuationProperty {
  id: string;
  name: string;
  group: string;
  type: string;
  pin: string | null;
  locality: string | null;
  occupancy: string | null;
  possession_status: string | null;
  value_mode: string;
  share_pct: string;
  current_value: string;
  invested: string;
  loans: string;
  net_value: string;
  annual_rent: string | null;
  appreciation_pct: string;
  source_label: string;
  as_of: string;
  revised: boolean;
  lower_confidence: boolean;
  needs_worth_about_today: boolean;
  performance_eligible: boolean;
}

export interface PropertyValuationData {
  property: PropertyValuationProperty;
  valuations: ValuationEntry[];
}

export interface IndexEstimate {
  value: string;
  source_label: string;
  as_of: string;
  revised: boolean;
  lower_confidence: boolean;
  residential_index_guide: boolean;
  disclaimer: string;
}

export interface UpdateValueInitial {
  value: string;
  as_of: string;
  source: string | null;
  note: string | null;
}

export interface UpdateValuePayload {
  value: string;
  as_of: string;
  source: string;
  note: string | null;
}

export interface PropertyValuationTabProps {
  data: PropertyValuationData;
  estimate: IndexEstimate | null;
  onUpdateValue: () => void;
}

export interface UpdateValueSheetProps {
  open: boolean;
  initialValue: UpdateValueInitial;
  estimate: IndexEstimate | null;
  onSave: (v: UpdateValuePayload) => void;
  onCancel: () => void;
}

export interface IndexEstimateBlockProps {
  estimate: IndexEstimate;
  previousEstimate: IndexEstimate | null;
  fixed: boolean;
  onFixedChange: (next: boolean) => void;
}

export interface IndexCheckUsePayload {
  value: string;
  as_of: string;
  source: "index_estimate_accepted";
}

export interface IndexCheckCardProps {
  property: PropertyValuationProperty;
  estimate: IndexEstimate;
  onKeep: () => void;
  onUse: (payload: IndexCheckUsePayload) => void;
  onEnter: () => void;
  onRatePerSqFt: () => void;
}
