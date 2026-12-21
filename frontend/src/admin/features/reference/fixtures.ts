import type { AdminMe } from "../../lib/adminTypes";
import type { ReferenceData } from "./referenceApi";
export const escalationQueue: ReferenceData = {
  tab: "escalation", selected_id: "kotak", current_email: "mfa••••@example.test", fetched_email: "mfa••••s@example.test", phone: "1800 ••• 0909",
  rows: [
    { id: "kotak", kind: "AMC", name: "Kotak Mahindra AMC", fetched_value: "service email + toll-free", source_label: "AMFI AMC list ↗", source_url: "https://example.test/amfi", status: "Changed" },
    { id: "hdfc", kind: "Bank", name: "HDFC Bank", fetched_value: "Principal nodal officer", source_label: "RBI list ↗", source_url: "https://example.test/rbi", status: "New" },
    { id: "star", kind: "Insurer", name: "Star Health", fetched_value: "Grievance officer", source_label: "IRDAI list ↗", source_url: "https://example.test/irdai", status: "New" },
    { id: "kfin", kind: "RTA", name: "KFintech", fetched_value: "Investor service email", source_label: "kfintech.com ↗", source_url: "https://example.test/kfin", status: "Verified 28 Nov" },
    { id: "sebi", kind: "Regulator", name: "SEBI SCORES", fetched_value: "scores.sebi.gov.in", source_label: "sebi.gov.in ↗", source_url: "https://example.test/sebi", status: "Verified 20 Nov" },
  ],
};
export const referenceOps: AdminMe = { id: "ops-alpha", name: "Alpha", email: "alpha@example.test", role: "ops", permissions: ["refdata.edit", "refdata.taxclass"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
export const referenceReviewer: AdminMe = { ...referenceOps, id: "reviewer-beacon", role: "reviewer", permissions: ["refdata.taxclass"] };
