import type { ArnSuggestion, ContactDraft, ContactOut, ContactsFixture, EscalationStep, FundHouseEntry, LookupResult } from "../contactsTypes";

const step = (kind: EscalationStep["kind"], name: string): EscalationStep => ({ kind, name, entry_id: null, verified_on: "2026-11-20", email: null, phone: null, url: null });
const contact = (id: string, values: Partial<ContactOut>): ContactOut => ({
  id, household_member_id: null, role: "mf_distributor", name: "", firm: null,
  phone: null, whatsapp: null, email: null, office_address: null, registration_id: null,
  escalation_id: null, grievance_email: null, notes: null, source: "manual", whatsapp_same_as_phone: true,
  member_name: null, from_statement: false, format_warning: false, field_sources: {}, escalation: [],
  created_at: "2026-11-20T00:00:00Z", updated_at: "2026-11-20T00:00:00Z", ...values,
});
export const fxContacts: ContactsFixture = {
  contacts: [
    contact("c1", { name: "Rakesh Mehta", firm: "Mehta Investments, Pune", registration_id: "ARN-778899", from_statement: true, source: "amfi", phone: "+919876543210", whatsapp: "919876543210", email: "rakesh@example.test", escalation: [step("amc", "Alpha MF"), step("regulator", "AMFI")] }),
    contact("c2", { role: "ca", name: "Anita Kulkarni", firm: "Kulkarni & Associates", phone: "+919876543211", email: "anita@example.test", escalation: [step("regulator", "ICAI")] }),
    contact("c3", { role: "ria", name: "Vikram Rao", firm: "Rao Advisory LLP", household_member_id: "priya", member_name: "Priya", registration_id: "INA000012345", phone: "+919876543212", whatsapp: "919876543212", email: "vikram@example.test", escalation: [step("compliance", "Rao Advisory"), step("regulator", "SEBI SCORES")] }),
    contact("c4", { role: "insurance_agent", name: "Sunita Joshi", firm: "Example Life Insurance", household_member_id: "asha", member_name: "Asha", phone: "+919876543213", whatsapp: "919876543213", escalation: [step("insurer", "Example Life Insurance"), step("regulator", "IRDAI Bima Bharosa")] }),
    contact("c5", { role: "bank_rm", name: "Karan Malhotra", firm: "Example Bank, Baner branch", phone: "+919876543214", email: "karan@example.test", escalation: [step("bank", "Example Bank"), step("regulator", "RBI CMS")] }),
    contact("c6", { name: "Nikhil Desai", firm: "Desai Finserv", registration_id: "ARN-990011", from_statement: true, source: "amfi", phone: "+919876543215", email: "nikhil@example.test", escalation: [step("amc", "Beacon MF"), step("regulator", "AMFI")] }),
  ],
  suggestions: [{ arn: "ARN-112233", name: "Sharma Wealth Services", fund_count: 4, member_names: ["Rahul", "Priya"], amfi: "found" }],
};
export const fxEmpty: ContactsFixture = {
  contacts: [],
  suggestions: [...fxContacts.suggestions, { arn: "ARN-445566", name: null, fund_count: 1, member_names: ["Asha"], amfi: "not_found" }],
};

const distributorDraft: ContactDraft = {
  household_member_id: null, role: "mf_distributor", name: "Sharma Wealth Services",
  registration_id: "ARN-112233", firm: "Sharma Wealth Services", source: "amfi",
  phone: "+919876543210", whatsapp: "919876543210", whatsapp_same_as_phone: true,
  email: "contact@sharmawealth.example", office_address: "Office 4, Baner Road, Pune 411045",
  grievance_email: null, format_warning: false,
  field_sources: { name: "amfi", registration_id: "amfi", phone: "amfi", whatsapp: "auto", email: "amfi", firm: "amfi", office_address: "amfi", escalation: "directory" },
  escalation: [step("amc", "Alpha MF"), step("amc", "Beacon MF"), step("regulator", "AMFI")],
};
export const fxDrawerDistributor: { draft: ContactDraft; suggestion: ArnSuggestion } = {
  draft: distributorDraft, suggestion: { ...fxContacts.suggestions[0] },
};
const riaDraft: ContactDraft = {
  household_member_id: null, role: "ria", name: "Vikram Rao", registration_id: "INA000012345",
  firm: "Rao Advisory LLP", source: "sebi", phone: "+919987654552", whatsapp: "919987654552",
  whatsapp_same_as_phone: true, email: "info@raoadvisory.example",
  office_address: "2nd floor, MG Road, Bengaluru 560001", format_warning: false,
  field_sources: { name: "sebi", firm: "sebi", phone: "sebi", email: "sebi", office_address: "sebi", whatsapp: "auto", escalation: "directory" },
  escalation: [step("compliance", "Rao Advisory LLP"), step("regulator", "SEBI SCORES")],
};
export const fxDrawerRia: { draft: ContactDraft; lookup: LookupResult } = {
  draft: riaDraft,
  lookup: {
    status: "found", check: { kind: "ria", ok: true, normalised: "INA000012345" },
    fields: { name: riaDraft.name, registration_id: riaDraft.registration_id, firm: riaDraft.firm,
      phone: riaDraft.phone, email: riaDraft.email, office_address: riaDraft.office_address, source: "sebi" },
    field_sources: { ...riaDraft.field_sources }, register_as_of: "2026-11-20", valid: true,
  },
};
export const fxDrawerBank: { draft: ContactDraft; banks: EscalationStep[] } = {
  draft: {
    household_member_id: null, role: "bank_rm", name: "Karan Malhotra", firm: "Example Bank",
    source: "manual", phone: "+919765432118", whatsapp: "919765432118", whatsapp_same_as_phone: true,
    email: null, format_warning: false,
    field_sources: { name: "you", phone: "you", email: "you", whatsapp: "auto", firm: "directory", escalation: "directory" },
    escalation: [step("bank", "Example Bank"), step("regulator", "RBI CMS")],
  },
  banks: [step("bank", "Example Bank"), step("regulator", "RBI CMS")],
};
export const fxDrawerAmfiDown: { draft: ContactDraft; suggestion: ArnSuggestion } = {
  draft: {
    household_member_id: null, role: "mf_distributor", name: "", registration_id: "ARN-445566",
    firm: null, phone: null, whatsapp: null, email: null, office_address: null, grievance_email: null,
    source: "manual", whatsapp_same_as_phone: true, format_warning: false, field_sources: {}, escalation: [],
  },
  suggestion: { arn: "ARN-445566", name: null, fund_count: 1, member_names: ["Asha"], amfi: "unavailable" },
};
export const fxFundHouses: FundHouseEntry[] = [
  { kind: "amc", name: "Alpha MF", entry_id: "alpha-mf", verified_on: "2026-11-20", phone: "+919876543210", email: "service@alpha.example", url: null },
  { kind: "amc", name: "Beacon MF", entry_id: "beacon-mf", verified_on: "2026-11-20", phone: "+919876543211", email: "service@beacon.example", url: null },
  { kind: "rta", name: "CAMS", entry_id: "cams", verified_on: "2026-11-20", phone: "+919876543212", email: "service@cams.example", url: null },
  { kind: "rta", name: "KFintech", entry_id: "kfintech", verified_on: "2026-11-20", phone: "+919876543213", email: "service@kfintech.example", url: null },
];
export const fxFundHousesPriya: FundHouseEntry[] = [fxFundHouses[1], fxFundHouses[2]];
export const fxFundHousesUnverified: FundHouseEntry = { kind: "amc", name: "Unverified MF", entry_id: "unverified-mf", verified_on: null, phone: null, email: null, url: null };
