import type { ChangeSummary, FreshnessResponse, FreshnessRow } from "./types";

const settings = { amber_days: 30, red_days: 35 };
function row(member_id: string, name: string, relation: string, source: "cas" | "mfcentral", last_date: string, days: number, extra: Partial<FreshnessRow> = {}): FreshnessRow {
  const last_route = source === "cas" ? "upload_cas" : "fetch_mfcentral";
  return {
    member_id, name, relation, source, last_date, days, detail: "detailed",
    status: days > settings.red_days ? "outdated" : days >= settings.amber_days ? "due_soon" : "up_to_date",
    next_due: null, sources: [{ source, covered_to: last_date, detail: "detailed" }], last_route,
    routes: last_route === "upload_cas" ? ["upload_cas", "fetch_mfcentral"] : ["fetch_mfcentral", "upload_cas"],
    note: null, wait_until: null, fetched_at: source === "mfcentral" ? `${last_date}T10:42:00+05:30` : null,
    reminders_on: true, ...extra,
  };
}
const response = (rows: FreshnessRow[]): FreshnessResponse => ({
  as_of: "2026-11-30T10:42:00+05:30", ...settings, mfc_live: true, rows,
});
export const fxAllCurrent = response([
  row("rahul", "Rahul", "Self", "mfcentral", "2026-11-28", 2),
  row("priya", "Priya", "Spouse", "cas", "2026-11-30", 0),
  row("asha", "Asha", "Mother", "cas", "2026-11-20", 10),
]);
export const fxPriyaOutdated = response([
  fxAllCurrent.rows[0], row("priya", "Priya", "Spouse", "cas", "2026-10-24", 37),
  row("asha", "Asha", "Mother", "cas", "2026-10-31", 30),
]);
export const fxMfcFetchedToday = response([
  row("rahul", "Rahul", "Self", "mfcentral", "2026-11-30", 0, {
    routes: ["upload_cas"], note: "wait_until", wait_until: "2026-12-01", next_due: "2026-12-01",
  }), fxAllCurrent.rows[1], fxPriyaOutdated.rows[2],
]);
export const fxMfcPausedAndDown = response([
  // FR 7 calls 34 days outdated; the settings classify it as due soon.
  row("rahul", "Rahul", "Self", "mfcentral", "2026-10-27", 34, { note: "not_responding", routes: ["upload_cas"] }),
  row("priya", "Priya", "Spouse", "mfcentral", "2026-11-28", 2, { note: "wait_until", wait_until: "2026-12-03", routes: ["upload_cas"] }),
  row("asha", "Asha", "Mother", "cas", "2026-11-30", 0),
]);
export const fxBothSources = response([
  { ...fxPriyaOutdated.rows[0], sources: [
    { source: "mfcentral", covered_to: "2026-11-28", detail: "detailed" },
    { source: "cas", covered_to: "2026-10-31", detail: "detailed" },
  ] }, ...fxPriyaOutdated.rows.slice(1),
]);
export const fxAshaFiftySeven: FreshnessResponse = { ...response([
  row("rahul", "Rahul", "Self", "cas", "2026-10-31", 26),
  row("priya", "Priya", "Spouse", "cas", "2026-10-24", 33),
  row("asha", "Asha", "Mother", "cas", "2026-09-30", 57),
]), as_of: "2026-11-26T10:42:00+05:30" };
export const fxNoStatement = response([{
  ...fxAllCurrent.rows[2], status: "no_statements", days: null, last_date: null, source: null, detail: null,
  sources: [], last_route: null, routes: ["upload_cas"], fetched_at: null,
}]);
export const fxFlagOff: FreshnessResponse = { ...fxPriyaOutdated, mfc_live: false,
  rows: fxPriyaOutdated.rows.map(item => ({ ...item, routes: ["upload_cas"], note: null, wait_until: null })),
};
export const fxTwoOutdated = response([
  fxPriyaOutdated.rows[0], fxPriyaOutdated.rows[1],
  row("asha", "Asha", "Mother", "cas", "2026-10-04", 57),
]);
export const fxChangeSummary: ChangeSummary = {
  member_id: "asha", member_name: "Asha", statement_to: "2026-10-31", replaces_to: "2026-09-30",
  new_transactions: 2, breakdown: { sip_instalments: 1, purchases: 1, redemptions: 0, switches: 0, other: 0 },
  new_funds: ["Delta Short Duration"], new_folios: 0, value_change: "18240.00",
  missing_folios: [{ folio_masked: "••••4471", fund_name: "Beacon Liquid", last_seen_as_of: "2026-09-30" }],
};
