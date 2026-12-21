export type ContactRole = "mf_distributor" | "ria" | "ca" | "insurance_agent" | "bank_rm" | "stockbroker" | "pms_aif";
export type ContactSource = "manual" | "amfi" | "sebi" | "irdai";
export type FieldSource = "amfi" | "sebi" | "irdai" | "directory" | "auto" | "you";
export type RegKind = "arn" | "euin" | "ria" | "broker" | "pms" | "aif" | "rta";
export interface FormatCheck { kind: RegKind | null; ok: boolean; normalised: string }
export interface EscalationStep {
  kind: "amc" | "rta" | "compliance" | "bank" | "insurer" | "regulator" | "override";
  name: string;
  email?: string | null;
  phone?: string | null;
  url?: string | null;
  entry_id?: string | null;
  verified_on?: string | null;
}
export interface ContactIn {
  household_member_id: string | null;
  role: ContactRole;
  name: string;
  firm?: string | null;
  phone?: string | null;
  whatsapp?: string | null;
  email?: string | null;
  office_address?: string | null;
  registration_id?: string | null;
  escalation_id?: string | null;
  grievance_email?: string | null;
  notes?: string | null;
  source?: ContactSource;
  whatsapp_same_as_phone?: boolean;
}
export interface ContactOut extends ContactIn {
  id: string;
  member_name: string | null;
  from_statement: boolean;
  format_warning: boolean;
  field_sources: Record<string, FieldSource>;
  escalation: EscalationStep[];
  created_at: string;
  updated_at: string;
}
export interface ArnSuggestion {
  arn: string;
  name: string | null;
  fund_count: number;
  member_names: string[];
  amfi: "found" | "not_found" | "unavailable";
}
export interface ContactDraft extends ContactIn {
  field_sources: Record<string, FieldSource>;
  escalation: EscalationStep[];
  format_warning: boolean;
}
export interface LookupResult {
  status: "found" | "not_found" | "unavailable";
  check: FormatCheck;
  fields: Partial<ContactIn>;
  field_sources: Record<string, FieldSource>;
  register_as_of: string | null;
  valid: boolean | null;
}
export interface EmailDraft { to: string; contact_name: string; folios: [string, string][] }
export interface ContactLinkTarget { id: string; name: string; role: ContactRole; firm: string | null; removed: boolean }
export interface ContactsFixture { contacts: ContactOut[]; suggestions: ArnSuggestion[] }
export type ContactsView = "people" | "fund-houses";
export interface FundHouseEntry extends EscalationStep { kind: "amc" | "rta" }
