import type { ContactOut, ContactsFixture, EscalationStep } from "../contactsTypes";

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
