import type { ReportJob, ReportProgress, SavedReport } from "../../../lib/reports/reportsTypes";
import { comparePdf } from "../../../features/mutual-funds/fixtures/whatIfFixtures";

export const members = [
  { id: "00000000-0000-4000-8000-000000000001", name: "Rahul" },
  { id: "00000000-0000-4000-8000-000000000002", name: "Priya" },
  { id: "00000000-0000-4000-8000-000000000003", name: "Asha" },
];
export const taxReport = {
  open: true, members, availableYears: ["2026-27"], taxYear: "2026-27", scope: "family", ruleVersion: "v2026.1",
};
export const jobPriya2of3: ReportProgress = {
  line: "Rahul's part done · Priya's part (2 of 3)…", percent: 50, partsDone: 1, partsTotal: 3, partName: "Priya",
};
export const saved: SavedReport = {
  fileName: "Capital-Gains-Tax_Sharma-family_FY2026-27.pdf",
  chips: ["3 members", "21 pages", "46 lots sold", "1 lot with unknown date, listed separately", "Rules v2026.1"], vaultFull: false,
};
export const vaultFull: SavedReport = { ...saved, vaultFull: true };
export const preparing: ReportJob = {
  job_id: "00000000-0000-4000-8000-000000000011", status: "preparing", kind: "tax", parts_done: 1, parts_total: 3, part_name: "Priya",
};
export const ready: ReportJob = {
  ...preparing, status: "ready", parts_done: 3, pages: 21, file_name: saved.fileName, chips: saved.chips,
  vault_full: false, saved_document_id: "00000000-0000-4000-8000-000000000012",
};
export const failed: ReportJob = { ...preparing, status: "failed" };
export const view18 = {
  filter: { type_key: "fund_note", tag: "tax" }, viewCount: 18, totalCount: 42,
  selectedIds: ["00000000-0000-4000-8000-000000000021", "00000000-0000-4000-8000-000000000022", "00000000-0000-4000-8000-000000000023"],
};
export const whatIfReport = { ...comparePdf, monthLabel: "Nov 2026" };
