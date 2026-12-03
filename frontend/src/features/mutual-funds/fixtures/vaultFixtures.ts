import type { VaultDocument, VaultFolio, VaultPageData, VaultRequest, VaultInbox, VaultForwardingData, VaultTutorialData, VaultWrittenInstructionsData } from "../vault/vaultTypes";
import { vaultTutorialCopy } from "../vault/vaultCopy";

const members = [{ id: "rahul", name: "Rahul" }, { id: "priya", name: "Priya" }, { id: "asha", name: "Asha" }];
const documents: VaultDocument[] = [
  { id: "doc-1", kind: "soa", title: "Alpha Flexi Cap ••••2210", folio_masked: "••••2210", member_id: "rahul", member_label: "Rahul", issuer: "CAMS", period_label: "Oct 2026", how_it_came: "Forwarded", added_on: "02 Nov 2026", report_kind: null, status: "filed" },
  { id: "doc-2", kind: "confirmation", title: "Crest Mid Cap ••••5530", folio_masked: "••••5530", member_id: "priya", member_label: "Priya", issuer: "KFintech", period_label: "Nov 2026", how_it_came: "Upload", added_on: "20 Nov 2026", report_kind: null, status: "filed" },
  { id: "doc-3", kind: "soa", title: "Beacon Large Cap ••••8841", folio_masked: "••••8841", member_id: "rahul", member_label: "Rahul", issuer: "KFintech", period_label: "Nov 2026", how_it_came: "Request", added_on: "15 Nov 2026", report_kind: null, status: "filed" },
  { id: "doc-4", kind: "gains", title: "All CAMS folios", folio_masked: null, member_id: "rahul", member_label: "Rahul", issuer: "CAMS", period_label: "FY 2025-26", how_it_came: "Forwarded", added_on: "03 Apr 2026", report_kind: null, status: "filed" },
  { id: "doc-5", kind: "confirmation", title: "Crest Mid Cap ••••5530", folio_masked: "••••5530", member_id: "priya", member_label: "Priya", issuer: "KFintech", period_label: "Nov 2026", how_it_came: "Upload", added_on: "20 Nov 2026", report_kind: null, status: "filed" },
  { id: "doc-6", kind: "form", title: "Crest Mid Cap ••••5530", folio_masked: "••••5530", member_id: "priya", member_label: "Priya", issuer: "You", period_label: "—", how_it_came: "Upload", added_on: "10 Sep 2026", report_kind: null, status: "filed" },
  { id: "doc-7", kind: "report", title: "Sharma family", folio_masked: null, member_id: null, member_label: "Family", issuer: "Unifolio", period_label: "FY 2026-27", how_it_came: "Created", added_on: "27 Nov 2026", report_kind: "tax", status: "filed" },
];
const folios: VaultFolio[] = [
  { id: "folio-2210", member_id: "rahul", fund: "Alpha Flexi Cap", folio_masked: "••••2210", registrar: "CAMS", latest_soa: "02 Nov 2026", status: "have", status_label: "Have" },
  { id: "folio-8841", member_id: "rahul", fund: "Beacon Large Cap", folio_masked: "••••8841", registrar: "KFintech", latest_soa: "15 Nov 2026", status: "have", status_label: "Have" },
  { id: "folio-5530", member_id: "priya", fund: "Crest Mid Cap", folio_masked: "••••5530", registrar: "CAMS", latest_soa: null, status: "requested", status_label: "Requested 25 Nov" },
  { id: "folio-4471", member_id: "asha", fund: "Zeta Liquid", folio_masked: "••••4471", registrar: "KFintech", latest_soa: null, status: "missing", status_label: "Missing" },
  { id: "folio-1094", member_id: "rahul", fund: "Echo ELSS Tax Saver", folio_masked: "••••1094", registrar: "CAMS", latest_soa: "10 Oct 2026", status: "have", status_label: "Have" },
  { id: "folio-7702", member_id: "asha", fund: "Delta Short Duration", folio_masked: "••••7702", registrar: "KFintech", latest_soa: "31 Oct 2026", status: "have", status_label: "Have" },
];
const waiting: VaultRequest = { id: "request-1", state: "waiting", registrar: "CAMS", count: 2, ago: "25 min ago", title: "Waiting for CAMS", detail: "Requested 25 min ago for 2 folios. It usually arrives within an hour, and lands here by itself." };
const base: VaultPageData = {
  state: "ready", view: "all", as_of: "30 Nov 2026", family: "Sharma family", members,
  forwarding_enabled: true, first_visit: false, cas_help: false, documents, folios,
  counts: { have: 4, requested: 1, missing: 1 }, filters: { member: "all", type: "all", fund: "all", year: "all", q: "" },
  activity: [], setup: null, storage: null, request: waiting, cas: null,
};
const activity: VaultPageData["activity"] = [
  { id: "activity-1", when: "Today 10:42", sender: "KFintech", detail: "SOA · Zeta Liquid ••••4471 · Asha", outcome: "needs_password", label: "Needs password" },
  { id: "activity-2", when: "Today 09:15", sender: "CAMS", detail: "CAS (detailed) · Rahul · to 31 Oct 2026", outcome: "cas_not_kept", label: "CAS received, not kept" },
  { id: "activity-3", when: "28 Nov", sender: "CAMS", detail: "SOA · Alpha Flexi Cap ••••2210 · Rahul", outcome: "filed", label: "Filed" },
  { id: "activity-4", when: "24 Nov", sender: "offers@deals.example", detail: "Your mutual fund statement – act now", outcome: "rejected", label: "Rejected" },
];
// One deterministic fixture per Card A reference, plus loading/error/empty and flag off.
export const vaultFixtures = {
  all: base, // 05/01
  byFolio: { ...base, view: "by-folio" }, // 05/02
  firstVisit: { ...base, first_visit: true, cas_help: true, documents: [], request: null }, // 05/03
  created: { ...base, view: "created", documents: [documents[6],
    { ...documents[6], id: "report-2", title: "Journal (#tax, #rebalance) + Tax & Gains", added_on: "20 Nov 2026", report_kind: "journal" },
    { ...documents[6], id: "report-3", title: "Full report", period_label: "To 25 Nov 2026", added_on: "26 Nov 2026" },
  ] }, // 05/11
  setup: { ...base, setup: { done: false, steps: [
    { title: "Upload what you have", detail: "3 statements filed", state: "done" },
    { title: "Request what is missing", detail: "2 folios waiting · CAMS, 25 min ago", state: "current" },
    { title: "Make it automatic", detail: "Off: new statements need a request each time", state: "todo" },
  ] } }, // VS/06
  setupDone: { ...base, setup: { done: true, steps: [] }, request: null }, // VS/07
  casHelp: { ...base, first_visit: true, cas_help: true, documents: [], request: null }, // VX/01
  cas: { ...base, activity, cas: { id: "held-cas", registrar: "CAMS", member: "Rahul", detail: "(Rahul, statements up to 31 Oct 2026). CAS files aren't kept in the Vault. Import it to bring Rahul's data up to date; if you don't, we delete it within 24 hours." } }, // VX/03
  storage: { ...base, storage: {
    used_bytes: 462000000, limit_bytes: 500000000, pct: 92, label: "462 MB of 500 MB",
    buckets: [
      { id: "statements", bytes: 301000000, files: 612, label: "Statements 301 MB · 612 files" },
      { id: "uploads", bytes: 121000000, files: 44, label: "Your uploads 121 MB · 44 files" },
      { id: "reports", bytes: 40000000, files: 23, label: "Reports 40 MB · 23 files" },
    ], free_tiles: [
      { id: "photos", title: "Large photos", detail: "9 uploads over 5 MB · 68 MB" },
      { id: "old-reports", title: "Reports you can create again", detail: "14 reports older than a year · 29 MB" },
      { id: "sold", title: "Statements for sold funds", detail: "3 folios with no units left · 22 MB" },
    ],
  } }, // VX/07
  activity: { ...base, activity },
  inbox: { ...base, activity: [activity[0],
    { ...activity[1], label: "Not kept (a CAS) · Import it" },
    { id: "inbox-3", when: "25 Nov", sender: "NSDL", detail: "e-CAS · October 2026", outcome: "cas_not_kept", label: "Not kept (a CAS) · Import it" },
    { ...activity[3], sender: "unknown@offers.example", detail: "Not from a fund house" },
  ] }, // VF/06
  waiting: { ...base, view: "by-folio", request: waiting }, // VR/06
  overdue: { ...base, view: "by-folio", request: { ...waiting, state: "overdue", ago: "26 hours ago", title: "Not arrived yet from CAMS", detail: "Requested 26 hours ago for 2 folios. Check your spam folder, or request again. It closes by itself in 2 days." } }, // VR/07
  arrived: { ...base, request: { ...waiting, state: "arrived", title: "2 statements arrived from CAMS", detail: "and were filed to Alpha Flexi Cap and Echo ELSS. Your request is closed." }, documents: [
    { ...documents[0], period_label: "Since 2019", added_on: "Today 11:05" },
    { ...documents[0], id: "arrived-echo", title: "Echo ELSS Tax Saver ••••1094", folio_masked: "••••1094", period_label: "Since 2021", added_on: "Today 11:05" },
    documents[1], documents[2], documents[3],
  ] }, // VR/08
  loading: { ...base, state: "loading", documents: [] },
  error: { ...base, state: "error", documents: [] },
  empty: { ...base, state: "empty", documents: [], folios: [], request: null, counts: { have: 0, requested: 0, missing: 0 } },
  flagOff: { ...base, forwarding_enabled: false, activity: [] },
} satisfies Record<string, VaultPageData>;

export const vaultChoiceFixtures = {
  choose: { forwarding_enabled: true, folio: null }, // VS/01, VR/01
  flagOff: { forwarding_enabled: false, folio: null },
  oneFolio: { forwarding_enabled: true, folio: { id: "folio-1094", fund: "Echo ELSS", last4: "1094", member: "Rahul", registrar: "CAMS" } }, // VS/08
} satisfies Record<string, import("../vault/vaultTypes").VaultChoiceData>;
const readFile: import("../vault/vaultTypes").VaultUploadFile = {
  id: "read-soa", name: "CAMS_SOA_2210_Oct26.pdf", result: "read", kind: "soa", member_id: "rahul",
  folio_id: "folio-2210", fund: "Alpha Flexi Cap ••••2210", period: "1 Oct – 31 Oct 2026", issuer: "CAMS",
};
const uploadBase: import("../vault/vaultTypes").VaultUploadData = { files: [], consent_required: false, error: null, filed: [], gaps: [] };
export const vaultUploadFixtures = {
  drop: uploadBase, // VS/02, 05/05
  read: { ...uploadBase, files: [readFile] }, // 05/06
  locked: { ...uploadBase, files: [{ ...readFile, id: "locked-soa", name: "KFin_SOA_4471.pdf", result: "locked", member_id: "asha", folio_id: "folio-4471", issuer: "KFintech" }] }, // 05/07
  unreadable: { ...uploadBase, files: [{ ...readFile, id: "photo", name: "Photo_0312.jpg", result: "unreadable", kind: "other", member_id: null, folio_id: null, fund: "", period: "", issuer: "" }] }, // 05/08
  mixedCas: { ...uploadBase, files: [readFile, { ...readFile, id: "cas-file", name: "CAS_Rahul_Oct2026.pdf", result: "cas" }] }, // VX/02: result cas is never a savable Vault kind
  consent: { ...uploadBase, consent_required: true, files: [readFile] },
  gaps: { ...uploadBase, filed: ["Alpha Flexi Cap ••••2210 · SOA · Rahul", "Crest Mid Cap ••••5530 · SOA · Priya", "Beacon Large Cap ••••8841 · Capital gains · Rahul"], gaps: [
    { folio_id: "folio-8841", label: "Beacon Large Cap ••••8841 (KFintech)" },
    { folio_id: "folio-1094", label: "Echo ELSS ••••1094 (CAMS)" },
  ] }, // VS/03
} satisfies Record<string, import("../vault/vaultTypes").VaultUploadData>;
const plan: import("../vault/vaultTypes").VaultRequestPlan = {
  member_id: "rahul", member_name: "Rahul", period_from: null, period_to: null, forwarding_enabled: true, error: null,
  groups: [
    { registrar: "CAMS", folios: [{ id: "folio-2210", number: "2210", label: "Alpha Flexi Cap ••••2210", selected: true }, { id: "folio-1094", number: "1094", label: "Echo ELSS ••••1094", selected: true }] },
    { registrar: "KFintech", folios: [{ id: "folio-8841", number: "8841", label: "Beacon Large Cap ••••8841", selected: true }] },
  ],
};
export const vaultPlanFixtures = {
  forwardingOn: plan, // VS/04, VR/02
  forwardingOff: { ...plan, forwarding_enabled: false },
  error: { ...plan, error: "request_failed" },
} satisfies Record<string, import("../vault/vaultTypes").VaultRequestPlan>;
export const vaultOwnerFixtures = {
  unmatched: { document_id: "unmatched-doc", filename: "SOA_Folio_9912.pdf", folio_last4: "9912", members, suggested_name: null, selected_member_id: "asha" }, // 05/09
  addKavya: { document_id: "kavya-doc", filename: "SOA_Folio_6630.pdf", folio_last4: "6630", members, suggested_name: "Kavya Sharma", selected_member_id: null }, // VX/06
} satisfies Record<string, import("../vault/vaultTypes").VaultOwnerData>;
export const vaultAutomaticFixtures = { forwardingOn: { forwarding_enabled: true }, forwardingOff: { forwarding_enabled: false } }; // VS/05

export const vaultViewerFixture: import("../vault/vaultTypes").VaultViewerData = {
  document: documents[0], member: "Rahul", period: "1 Oct – 31 Oct 2026", date: "02 Nov 2026",
  filename: "CAMS_SOA_2210_Oct26.pdf", mime: "application/pdf", page: 1, pages: 2, size_label: "84 KB",
}; // 05/04: file contents arrive as a Blob, never as fixture metadata
export const vaultDeleteFixtures = {
  single: { documents: [{ id: "doc-1", label: "SOA · Alpha Flexi Cap ••••2210 · Oct 2026", registrar: "CAMS" }] }, // 05/10
  bulk: { documents: [
    { id: "doc-1", label: "SOA · Alpha Flexi Cap ••••2210 · Oct 2026", registrar: "CAMS" },
    { id: "doc-4", label: "Capital gains · All CAMS folios · FY 2025-26", registrar: "CAMS" },
    { id: "doc-7", label: "Tax report · Sharma family · FY 2026-27", registrar: "Unifolio" },
  ] }, // VX/08
} satisfies Record<string, import("../vault/vaultTypes").VaultDeleteData>;
export const vaultPasswordFixture: import("../vault/vaultTypes").VaultPasswordData = {
  id: "locked-soa", member: "Asha", registrar: "KFintech", fund: "Zeta Liquid", folio_last4: "4471", arrived_time: "10:42",
}; // VX/04, VF/07
export const vaultRejectedFixture: import("../vault/vaultTypes").VaultRejectedData = {
  date: "24 Nov", sender: "offers@deals.example", subject: "Your mutual fund statement – act now", attachment: "statement.pdf.exe", checks: [false, false, false],
}; // VX/05
export const vaultWaysFixtures = {
  forwardingOn: { forwarding_enabled: true, open_requests: 1, registrar: "CAMS" },
  forwardingOff: { forwarding_enabled: false, open_requests: 1, registrar: "CAMS" },
} satisfies Record<string, import("../vault/vaultTypes").VaultWaysData>; // VS/09
export const vaultOverdueFixture: import("../vault/vaultTypes").VaultOverdueData = {
  registrar: "KFintech", ago: "26 hours ago", folios: "Beacon Large Cap ••••8841 and Zeta Liquid ••••4471", forwarding_enabled: true,
}; // VX/09

const forwardingInbox: VaultInbox = { address: "statements+r7k2q9@in.unifolio.example", accepting: true, notify_attention: true, gmail_code: null, last_received: "today, 09:15" };
export const vaultForwardingFixtures = {
  address: { inbox: forwardingInbox, step: 1, provider: "gmail" }, // VF/01
  waiting: { inbox: forwardingInbox, step: 2, provider: "gmail" }, // VF/02
  code: { inbox: { ...forwardingInbox, gmail_code: "482913" }, step: 2, provider: "gmail" }, // VF/03
  filter: { inbox: forwardingInbox, step: 3, provider: "gmail" }, // VF/04
  done: { inbox: forwardingInbox, step: 4, provider: "gmail" }, // VF/05
} satisfies Record<string, VaultForwardingData>;
export const vaultForwardingSettingsFixture = forwardingInbox; // VF/08

// Approved timings for the CAMS and Gmail media in public/vault-tutorial/.
// Test fixtures only: production callers still need a metadata source.
const registrarChapterSeconds = [3.3, 10.8, 30.6, 43.1];
const camsTutorial: VaultTutorialData = {
  kind: "cams-soa", title: "How to request your Statement of Account from CAMS",
  video: "/vault-tutorial/cams-soa.mp4", poster: "/vault-tutorial/cams-soa.jpg", duration: 53, current_time: 21,
  chapters: vaultTutorialCopy.registrarChapters.map((label, index) => ({
    id: ["request", "form", "inbox", "back"][index], label, seconds: registrarChapterSeconds[index],
    text: ["Press Request Statement on CAMS. The official CAMS website opens in a new tab.", vaultTutorialCopy.fillForm.cams, "CAMS emails the PDF, usually within an hour.", vaultTutorialCopy.forwardingHelp][index],
  })),
  request_url: "https://www.camsonline.com/Investors/Statements/Single-Folio-Account-Statement", request_label: "Request Statement on CAMS ↗", forwarding_enabled: true, ended: false,
};
export const vaultWrittenInstructionsFixtures = {
  kfintech: {
    registrar: "KFintech", title: "How to request your Statement of Account from KFintech",
    steps: [
      "Press Request Statement on KFintech. The official KFintech website opens in a new tab.",
      vaultTutorialCopy.fillForm.kfintech,
      "KFintech emails the PDF, usually within an hour.",
      vaultTutorialCopy.forwardingHelp,
    ],
    request_url: "https://mfs.kfintech.com/investor/General/AccountStatement", request_label: "Request Statement on KFintech ↗",
  }, // VR/04: written steps only; no KFintech tutorial video.
} satisfies Record<string, VaultWrittenInstructionsData>;
export const vaultTutorialFixtures = {
  cams: camsTutorial, // VR/03
  reducedMotion: { ...camsTutorial, current_time: registrarChapterSeconds[3] }, // VR/05
  camsEnd: { ...camsTutorial, current_time: camsTutorial.duration, ended: true },
  gmail: {
    ...camsTutorial, kind: "gmail-forwarding", title: "Watch: set up forwarding in Gmail · 41 sec", video: "/vault-tutorial/gmail-forwarding.mp4", poster: "/vault-tutorial/gmail-forwarding.jpg", duration: 41, current_time: 0,
    chapters: vaultTutorialCopy.gmailChapters.map((label, index) => ({ id: ["address", "code", "filter", "done"][index], label, seconds: [2.9, 9.8, 23.0, 36.1][index], text: label })),
    request_url: null, request_label: null,
  },
} satisfies Record<string, VaultTutorialData>;
