import type { AllFolio, FolioHealthOut, HealthRow, HealthSource } from "./types";
const cas = (as_of = "2026-10-31"): HealthSource => ({ kind: "cas", detail: "detailed", as_of });
const mfc: HealthSource = { kind: "mfcentral", detail: "detailed", as_of: "2026-11-28" };
const row = (id: string, values: Partial<HealthRow>): HealthRow => ({
  id, folio_id: id, check: "nominee_missing", severity: "high", label: "No nominee",
  member_id: "asha", member_name: "Asha Sharma", initial: "A", fund_house: "Crest MF", fund_name: "Crest Mid Cap",
  folio_masked: "••••8820", source: cas(), detail: null, detail_secondary: null, fix: null, ...values,
});
export const fxNeedsAttention: FolioHealthOut = {
  as_of: "2026-11-28", folio_count: 12,
  counts: { nominee_missing: 2, kyc_action: 1, contact_differs: 1, missing: 1, all_good: 7 }, banners: [],
  rows: [
    row("missing-4471", { check: "missing_from_statement", severity: "medium", label: "Missing from latest statement", fund_house: "Beacon MF", fund_name: "Beacon Liquid", folio_masked: "••••4471", source: cas("2026-09-30"), detail: "in 30 Sep, not in 31 Oct", detail_secondary: "CAS to 30 Sep 2026 · 1,204.551 units" }),
    row("nominee-8820", {}),
    row("nominee-2381", { member_id: "rahul", member_name: "Rahul Sharma", initial: "R", fund_house: "Alpha MF", fund_name: "Alpha Flexi Cap", folio_masked: "••••2381", source: mfc }),
    row("kyc-6612", { check: "kyc_action", severity: "medium", label: "KYC on hold", member_id: "rahul", member_name: "Rahul Sharma", initial: "R", fund_house: "Evergreen MF", fund_name: "Evergreen ELSS", folio_masked: "••••6612", source: mfc, detail: 'MF Central gives the detail: "On hold · address proof"' }),
    row("contact-1934", { check: "contact_differs", severity: "medium", label: "Email differs", member_id: "rahul", member_name: "Rahul Sharma", initial: "R", fund_house: "Delta MF", fund_name: "Delta Short Duration", folio_masked: "••••1934", source: mfc, detail: "Folio email a••••@yahoo.com, not r••••@gmail.com like the rest" }),
  ], all_folios: [],
};
const all = (folio: string, values: Partial<AllFolio>): AllFolio => ({
  folio_id: folio, member_id: "rahul", member_name: "Rahul Sharma", initial: "R", fund_name: "Alpha Flexi Cap",
  folio_masked: `••••${folio}`, nominee: { state: "none", names: [], yes_no_only: false }, kyc: "OK", source: cas(), last_seen_note: null, ...values,
});
export const fxAllFolios: FolioHealthOut = {
  ...fxNeedsAttention,
  all_folios: [
    all("2381", { source: mfc, nominee: { state: "none", names: [], yes_no_only: true }, last_seen_note: "28 Nov · yes/no only" }),
    all("5520", { fund_name: "Beacon Large Cap", nominee: { state: "set", names: [{ name: "Priya Sharma", share: "100" }], yes_no_only: false } }),
    all("5507", { member_id: "priya", member_name: "Priya Sharma", initial: "P", fund_name: "Crest Mid Cap", source: cas("2026-10-24"), nominee: { state: "set", names: [{ name: "Rahul Sharma", share: "50" }, { name: "Arjun Sharma", share: "50" }], yes_no_only: false } }),
    all("8820", { member_id: "asha", member_name: "Asha Sharma", initial: "A", fund_name: "Crest Mid Cap" }),
    all("4471", { member_id: "asha", member_name: "Asha Sharma", initial: "A", fund_name: "Beacon Liquid", source: cas("2026-09-30"), nominee: { state: "from_date", names: [{ name: "Rahul Sharma", share: "100" }], yes_no_only: false }, last_seen_note: "30 Sep · missing since" }),
  ],
};
export const fxContacts: FolioHealthOut = {
  ...fxNeedsAttention,
  banners: [{ kind: "cas_contact", member_name: "Priya", count: 2, email_masked: "p••••@gmail.com" }],
  rows: [
    row("contact-5507", { check: "mobile_unknown", severity: "info", label: "Mobile unknown", member_id: "priya", member_name: "Priya Sharma", initial: "P", folio_masked: "••••5507", source: cas("2026-10-24"), detail: "p••••@gmail.com", detail_secondary: "Not in a CAS" }),
    row("contact-7710", { check: "mobile_unknown", severity: "info", label: "Mobile unknown", member_id: "priya", member_name: "Priya Sharma", initial: "P", fund_house: "Delta MF", fund_name: "Delta Short Duration", folio_masked: "••••7710", source: cas("2026-10-24"), detail: "p••••@gmail.com", detail_secondary: "Not in a CAS" }),
    row("contact-2381", { check: "contact_differs", severity: "info", label: "Email differs", member_id: "rahul", member_name: "Rahul Sharma", initial: "R", fund_house: "Alpha MF", fund_name: "Alpha Flexi Cap", folio_masked: "••••2381", source: mfc, detail: "r••••@gmail.com", detail_secondary: "+91 98•••••104" }),
    row("contact-1934", { ...fxNeedsAttention.rows[4], detail: "a••••@yahoo.com", detail_secondary: "+91 98•••••104" }),
  ],
};
export const fxKycCompare: FolioHealthOut = { ...fxNeedsAttention, rows: [fxNeedsAttention.rows[3]] };
export const fxMissing: FolioHealthOut = { ...fxNeedsAttention, rows: [fxNeedsAttention.rows[0]] };
// Reference only: FH 8 and 06 4 are not selectable live states. Summary CAS is rejected by the parser.
export const fxUnknown: FolioHealthOut = {
  ...fxNeedsAttention, counts: { ...fxNeedsAttention.counts, all_good: 4 },
  banners: [{ kind: "unknown_summary", member_name: "Priya", count: 3, email_masked: null }],
  rows: [
    row("unknown-7710", { check: "nominee_unknown", severity: "info", label: "Nominee unknown", member_id: "priya", member_name: "Priya Sharma", initial: "P", fund_house: "Delta MF", fund_name: "Delta Short Duration", folio_masked: "••••7710", source: { kind: "cas", detail: "summary", as_of: "2026-10-24" }, detail: "The last upload was a summary CAS, which doesn't list nominees." }),
    row("unknown-5507", { check: "nominee_unknown", severity: "info", label: "Nominee unknown", member_id: "priya", member_name: "Priya Sharma", initial: "P", folio_masked: "••••5507", source: { kind: "cas", detail: "summary", as_of: "2026-10-24" }, detail: "The last upload was a summary CAS, which doesn't list nominees." }),
    row("mobile-5507", { check: "mobile_unknown", severity: "info", label: "Mobile unknown", member_id: "priya", member_name: "Priya Sharma", initial: "P", folio_masked: "••••5507", source: { kind: "cas", detail: "summary", as_of: "2026-10-24" }, detail: "Not in a CAS" }),
  ],
};
// Older 06 data retained for comparison; UI continues to use five FH tiles and Source.
export const fxIssues06: FolioHealthOut = {
  ...fxNeedsAttention, counts: { nominee_missing: 3, kyc_action: 1, contact_differs: 0, missing: 1, all_good: 7 },
  rows: [fxNeedsAttention.rows[0], fxNeedsAttention.rows[1], row("nominee-1934", { member_id: "priya", member_name: "Priya Sharma", initial: "P", fund_house: "Delta MF", fund_name: "Delta Short Duration", folio_masked: "••••1934" }), { ...fxNeedsAttention.rows[2], source: cas() }, { ...fxNeedsAttention.rows[3], label: "KYC not validated", source: cas() }],
};
export const fxSubmitted: FolioHealthOut = { ...fxIssues06, rows: fxIssues06.rows.map((value, index) => index === 1 ? { ...value, fix: { state: "submitted", marked_at: "2026-11-20T10:00:00Z" } } : value) };
export const fxAllGood: FolioHealthOut = { ...fxNeedsAttention, counts: { nominee_missing: 0, kyc_action: 0, contact_differs: 0, missing: 0, all_good: 12 }, rows: [] };
export const fxEmptyFamily: FolioHealthOut = { as_of: null, folio_count: 0, counts: { nominee_missing: 0, kyc_action: 0, contact_differs: 0, missing: 0, all_good: 0 }, rows: [], all_folios: [], banners: [] };
export const fxFlagOn = { data: fxNeedsAttention, mfcLive: true };
export const fxFlagOff = { data: fxNeedsAttention, mfcLive: false };
export const fxCasOnly: FolioHealthOut = { ...fxNeedsAttention, folio_count: 2, counts: { nominee_missing: 1, kyc_action: 0, contact_differs: 0, missing: 1, all_good: 0 }, rows: fxNeedsAttention.rows.filter(value => value.source.kind === "cas") };
export const fxMfcOnly: FolioHealthOut = { ...fxNeedsAttention, folio_count: 3, counts: { nominee_missing: 1, kyc_action: 1, contact_differs: 1, missing: 0, all_good: 0 }, rows: fxNeedsAttention.rows.filter(value => value.source.kind === "mfcentral") };
export const fxMixed: FolioHealthOut = fxNeedsAttention;
