export type CheckKind = "nominee_missing" | "nominee_unknown" | "kyc_action" | "kyc_unknown" | "contact_differs" | "mobile_unknown" | "missing_from_statement" | "units_differ";
export type Severity = "high" | "medium" | "info";
export interface HealthSource { kind: "cas" | "mfcentral"; detail: "detailed" | "summary" | null; as_of: string | null }
export interface HealthCounts { nominee_missing: number; kyc_action: number; contact_differs: number; missing: number; all_good: number }
export interface HealthBanner { kind: "unknown_summary" | "cas_contact"; member_name: string; count: number; email_masked: string | null }
export interface HealthRow {
  id: string; folio_id: string; check: CheckKind; severity: Severity; label: string;
  member_id: string; member_name: string; initial: string; fund_house: string; fund_name: string;
  folio_masked: string; source: HealthSource; detail: string | null; detail_secondary: string | null;
  fix: { state: "open" | "submitted"; marked_at: string | null } | null;
}
export interface AllFolio {
  folio_id: string; member_id: string; member_name: string; initial: string; fund_name: string; folio_masked: string;
  nominee: { state: "set" | "none" | "unknown" | "from_date"; names: { name: string; share: string }[]; yes_no_only: boolean };
  kyc: string; source: HealthSource; last_seen_note: string | null;
}
export interface FolioHealthOut {
  as_of: string | null; folio_count: number; counts: HealthCounts; banners: HealthBanner[];
  rows: HealthRow[]; all_folios: AllFolio[];
}
export interface FixContext { memberName: string; fundName: string; registrar: "CAMS" | "KFintech" | null; mfcLive: boolean }
export interface FixSteps {
  title: string; intro: string | null; steps: string[];
  links: { label: string; kind: "registrar" | "mfcentral"; href: string | null }[];
}
