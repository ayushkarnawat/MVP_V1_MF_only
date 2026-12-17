export interface DashboardTiles {
  current_value: string | null;
  invested: string | null;
  loans: string | null;
  net_value: string | null;
  annual_rent: string | null;
  appreciation_pct: string | null;
  share_of_tracked_wealth_pct?: string | null;
  oldest_valuation_date?: string | null;
  excluded_count?: number;
  excluded_value?: string;
}

export interface PropertyView {
  id: string;
  name: string;
  group: string;
  type: string;
  pin: string | null;
  locality: string | null;
  occupancy: string;
  possession_status: string | null;
  value_mode: string;
  share_pct: string;
  current_value: string | null;
  invested: string;
  loans: string | null;
  net_value: string | null;
  annual_rent: string | null;
  appreciation_pct: string | null;
  source_label: string;
  as_of: string;
  revised?: boolean;
  lower_confidence?: boolean;
  needs_worth_about_today?: boolean;
  performance_eligible: boolean;
}

export interface DashboardData {
  as_of: string;
  scope: string;
  tiles: DashboardTiles;
  properties: PropertyView[];
}

export interface GrowthPoint {
  date: string;
  gross_value: string;
  net_value: string | null;
  invested: string;
  estimated?: boolean;
}

export interface GrowthData {
  property_id: string;
  points: GrowthPoint[];
}
