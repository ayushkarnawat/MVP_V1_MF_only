import type { Load } from "../../types";
import type { FundXray, XrayChangeKind, XrayChangeRow, XrayExposureRow, XrayFund, XraySectorTable } from "../xrayTypes";

const months: XraySectorTable["months"] = ["2026-08-01", "2026-09-01", "2026-10-01", "2026-11-01"];

function row(name: string, sector: string, previous: string | null, current: string | null, delta: string, kind: XrayChangeKind, highlighted: boolean): XrayChangeRow {
  return { key: `name:${name.toLowerCase()}`, isin: null, name, sector, previous, current, delta, kind, highlighted, was_name: null, demerger_from: null, demerger_to: [], effective: null };
}

const alphaRows = [
  row("Bharti Airtel", "Telecom", null, "1.8", "1.8", "new", true),
  row("Larsen & Toubro", "Capital goods", "2.1", "3.5", "1.4", "increased", true),
  row("Trent", "Retail", null, "1.2", "1.2", "new", true),
  row("Infosys", "IT", "6.2", "5.1", "-1.1", "decreased", true),
  row("Asian Paints", "Consumer", "1.3", null, "-1.3", "exited", true),
  row("ICICI Bank", "Banks", "5.6", "5.9", "0.3", "increased", false),
];
const crestRows = [
  row("Persistent Systems", "IT", "1.6", "2.8", "1.2", "increased", true),
  row("Max Healthcare", "Healthcare", null, "1.4", "1.4", "new", true),
  row("Coforge", "IT", null, "0.9", "0.9", "new", false),
  row("Voltas", "Consumer", null, "0.6", "0.6", "new", false),
  row("Cummins India", "Capital goods", "2.4", "1.9", "-0.5", "decreased", false),
  row("Federal Bank", "Banks", "1.2", null, "-1.2", "exited", true),
  row("Page Industries", "Consumer", "0.8", null, "-0.8", "exited", false),
];

function heat(sector: string, weight_now: string, cells: XraySectorTable["rows"][number]["cells"], behind_move: XraySectorTable["rows"][number]["behind_move"] = []): XraySectorTable["rows"][number] {
  return { sector, weight_now, cells, highlighted: cells.map(value => value === "2.1") as [boolean, boolean, boolean, boolean], behind_move };
}
const alphaHeat: XraySectorTable = { months, rows: [
  heat("Banks", "24.6", ["0.4", "-0.2", "0.3", "0.2"], [{ name: "ICICI Bank", delta: "0.3", kind: "increased" }]),
  heat("IT", "12.1", ["-0.3", "-0.6", "-0.4", "-1.1"], [{ name: "Infosys", delta: "-1.1", kind: "decreased" }]),
  heat("Capital goods", "8.9", ["0.2", "0.5", "0.8", "1.4"], [{ name: "Larsen & Toubro", delta: "1.4", kind: "increased" }]),
  heat("Telecom", "4.0", ["0.0", "0.1", "0.3", "1.8"], [{ name: "Bharti Airtel", delta: "1.8", kind: "new" }]),
  heat("Consumer", "6.2", ["0.1", "-0.2", "-0.5", "-1.3"], [{ name: "Asian Paints", delta: "-1.3", kind: "exited" }]),
] };
const beaconHeat: XraySectorTable = { months, rows: [
  heat("Banks", "29.1", ["0.1", "0.0", "0.2", "0.1"]),
  heat("Energy", "11.4", ["-0.1", "0.2", "0.0", "-0.2"]),
  heat("IT", "10.8", ["0.0", "-0.1", "0.1", "0.1"]),
  heat("Consumer", "8.0", ["0.2", "0.1", "0.0", "0.0"]),
  heat("Auto", "6.3", ["0.0", "0.0", "-0.1", "0.0"]),
] };
const crestHeat: XraySectorTable = { months, rows: [
  heat("IT", "14.2", ["0.2", "0.3", "0.1", "2.1"]),
  heat("Healthcare", "9.8", ["0.1", "0.0", "0.4", "1.4"]),
  heat("Capital goods", "11.0", ["0.6", "0.2", "-0.1", "-0.5"]),
  heat("Banks", "8.4", ["-0.2", "-0.1", "-0.3", "-1.2"]),
  heat("Consumer", "10.6", ["0.3", "-0.4", "0.0", "-0.2"]),
] };

function fund(scheme_id: string, name: string, rank: number, value: string, share_pct: string, category: string): XrayFund {
  return {
    scheme_id, name, rank, value, share_pct, category, amc_name: `${name.split(" ")[0]} Mutual Fund`,
    state: "ready", reason: null, published_on: "2026-11-10", current_month: "2026-11-01", previous_month: "2026-10-01", next_month_label: null,
    counts: { new: 0, exited: 0, moved: 0 },
    sector_strip: ["Banks", "IT", "Cap. goods", "Telecom", "Consumer"].map(sector => ({ sector, delta: "0.0" })),
    summary: { added: 0, exited: 0, biggest_increase: null, same_count: 0, small_moves: [] },
    rows: [], unchanged_count: 0, total_holdings: 0, bars: [], sector_table: { months, rows: [] },
    trends: { steady: null, newest: null }, exposure_banner: null,
  };
}

const alpha: XrayFund = {
  ...fund("alpha", "Alpha Flexi Cap", 1, "1125000", "23", "Flexi Cap"),
  counts: { new: 2, exited: 1, moved: 3 }, rows: alphaRows, unchanged_count: 22, total_holdings: 64,
  summary: { added: 2, exited: 1, biggest_increase: { name: "Larsen & Toubro", delta: "1.4" }, same_count: 22, small_moves: [] },
  bars: [alphaRows[0], alphaRows[1], alphaRows[2], alphaRows[5], alphaRows[3], alphaRows[4]],
  sector_strip: ["0.2", "-1.1", "1.4", "1.8", "-1.3"].map((delta, i) => ({ sector: ["Banks", "IT", "Cap. goods", "Telecom", "Consumer"][i], delta })),
  sector_table: alphaHeat,
  trends: {
    steady: { sector: "IT", months: 4, direction: "fell", from_weight: "14.5", to_weight: "12.1" },
    newest: { sector: "Telecom", from_weight: "2.2", to_weight: "4.0", top_stock: "Bharti Airtel" },
  },
  exposure_banner: { stock: "Bharti Airtel", direction: "rose", before: "0.8", after: "1.0", value: "1125000", fund_name: "Alpha", weight: "1.8" },
};
const beacon: XrayFund = {
  ...fund("beacon", "Beacon Large Cap", 2, "860000", "18", "Large Cap"), state: "no_changes", total_holdings: 32, unchanged_count: 32,
  summary: { added: 0, exited: 0, biggest_increase: null, same_count: 32, small_moves: [{ name: "HDFC Bank", delta: "0.2" }, { name: "Reliance", delta: "-0.2" }, { name: "TCS", delta: "0.1" }] },
  sector_strip: ["0.1", "0.0", "-0.1", "0.0", "0.1"].map((delta, i) => ({ sector: ["Banks", "IT", "Cap. goods", "Telecom", "Consumer"][i], delta })),
  sector_table: beaconHeat,
};
const crest: XrayFund = {
  ...fund("crest", "Crest Mid Cap", 3, "540000", "11", "Mid Cap"),
  counts: { new: 3, exited: 2, moved: 2 }, rows: crestRows, unchanged_count: 31,
  summary: { added: 3, exited: 2, biggest_increase: { name: "Persistent Systems", delta: "1.2" }, same_count: 31, small_moves: [] },
  bars: [crestRows[1], crestRows[0], crestRows[2], crestRows[4], crestRows[6], crestRows[5]],
  sector_strip: ["-0.4", "0.9", "0.6", "-0.2", "-1.0"].map((delta, i) => ({ sector: ["Banks", "IT", "Cap. goods", "Telecom", "Consumer"][i], delta })),
  sector_table: crestHeat,
};

function exposure(name: string, sector: string, before: string, after: string, delta: string, fund_name: string, flag: "new" | "exited" | null = null): XrayExposureRow {
  return { name, isin: null, sector, before, after, delta, caused_by: [{ fund_name, flag }] };
}
const exposureRows: XrayExposureRow[] = [
  exposure("Bharti Airtel", "Telecom", "0.8", "1.0", "0.2", "Alpha", "new"),
  exposure("Larsen & Toubro", "Capital goods", "1.5", "1.8", "0.3", "Alpha"),
  exposure("Persistent Systems", "IT", "0.2", "0.3", "0.1", "Crest"),
  exposure("Trent", "Retail", "0.1", "0.3", "0.2", "Alpha", "new"),
  { ...exposure("HDFC Bank", "Banks", "6.0", "6.1", "0.1", "Alpha"), caused_by: [{ fund_name: "Alpha", flag: null }, { fund_name: "Beacon", flag: null }] },
  exposure("Infosys", "IT", "3.4", "3.0", "-0.4", "Alpha"),
  exposure("Asian Paints", "Consumer", "0.4", "0.2", "-0.2", "Alpha", "exited"),
  exposure("Federal Bank", "Banks", "0.1", "0.0", "-0.1", "Crest", "exited"),
  exposure("Cummins India", "Capital goods", "0.3", "0.2", "-0.1", "Crest"),
];

// State numbers intentionally preserve the drawings, including their inconsistent totals.
export const fxEquityDefault: FundXray = {
  scope: "aggregate", member_id: null, member_name: null, computed_at: "2026-11-25T10:00:00+05:30", data_as_of: "2026-10-31",
  pair: { previous_month: "2026-10-01", current_month: "2026-11-01" },
  thresholds: { change_pct: "0.25", highlight_pct: "1", highlight_sector_pct: "2", exposure_pct: "0.1" },
  funds: [alpha, beacon, crest], skipped_debt: null,
  hero: { changes_total: 14, funds_ready: 3, sector_up: { sector: "Telecom", delta: "0.3" }, sector_down: { sector: "IT", delta: "-0.4" }, chips: [exposureRows[0], exposureRows[1], exposureRows[5]] },
  exposure: { rows: exposureRows, count: 9, threshold: "0.1" }, by_fund: [],
};

export const fxAnotherFund: FundXray = structuredClone(fxEquityDefault);
export const fxSectorFocus: FundXray = structuredClone(fxEquityDefault);
export const fxExposure: FundXray = structuredClone(fxEquityDefault);
export const fxNoChanges: FundXray = structuredClone(fxEquityDefault);

const echoRows = [
  row("Sun Pharma", "Healthcare", "2.3", "3.4", "1.1", "increased", true),
  row("Zydus Lifesciences", "Healthcare", null, "0.9", "0.9", "new", false),
  row("Kotak Bank", "Banks", "4.4", "3.6", "-0.8", "decreased", false),
  row("Tata Steel", "Metals", "1.0", null, "-1.0", "exited", true),
];
const echo: XrayFund = {
  ...fund("echo", "Echo ELSS Tax Saver", 1, "410000", "38", "ELSS"),
  counts: { new: 1, exited: 1, moved: 2 }, rows: echoRows, bars: echoRows, unchanged_count: 40,
  summary: { added: 1, exited: 1, biggest_increase: { name: "Sun Pharma", delta: "1.1" }, same_count: 40, small_moves: [] },
};
export const fxMemberPriya: FundXray = {
  ...structuredClone(fxEquityDefault), scope: "member", member_id: "priya", member_name: "Priya",
  funds: [echo, { ...structuredClone(alpha), rank: 2 }, { ...fund("gamma", "Gamma Small Cap", 3, "235000", "22", "Small Cap"), counts: { new: 4, exited: 3, moved: 1 } }],
  hero: { changes_total: 12, funds_ready: 3, sector_up: { sector: "Healthcare", delta: "0.4" }, sector_down: null,
    chips: [exposure("Sun Pharma", "Healthcare", "1.1", "1.5", "0.4", "Echo"), exposure("Kotak Bank", "Banks", "2.0", "1.7", "-0.3", "Echo")] },
};
export const fxHoldingsNotAvailable: FundXray = structuredClone(fxEquityDefault);
fxHoldingsNotAvailable.funds[2] = {
  ...fund("crest", "Crest Mid Cap", 3, "540000", "11", "Mid Cap"), state: "holdings_not_available", published_on: null, previous_month: null, current_month: null,
  reason: "Crest Mutual Fund doesn’t publish its monthly holdings in a file we can read yet. We’re working on it, and its X-Ray will appear here as soon as we can.",
};
fxHoldingsNotAvailable.hero = { ...fxHoldingsNotAvailable.hero, changes_total: 11, funds_ready: 2 };

export const fxOneMonth: FundXray = structuredClone(fxEquityDefault);
fxOneMonth.funds[1] = { ...fund("beacon", "Beacon Large Cap", 2, "860000", "18", "Large Cap"), state: "one_month", previous_month: null, next_month_label: "2026-12-01" };

export const fxRenamedDemerged: FundXray = structuredClone(fxEquityDefault);
const parent = { ...row("Orion Industries", "Diversified", "2.0", null, "-2.0", "demerger", false), key: "INE001X01010", isin: "INE001X01010", demerger_from: "INE001X01010", demerger_to: ["INE002X01010", "INE003X01010"], effective: "2026-10-14" };
fxRenamedDemerged.funds[0].rows = [
  ...structuredClone(alphaRows.slice(0, 2)),
  parent,
  { ...row("Orion Consumer", "Consumer", null, "1.3", "1.3", "demerger", false), key: "INE002X01010", isin: "INE002X01010", demerger_from: parent.isin, demerger_to: parent.demerger_to, effective: parent.effective },
  { ...row("Orion Engineering", "Capital goods", null, "0.7", "0.7", "demerger", false), key: "INE003X01010", isin: "INE003X01010", demerger_from: parent.isin, demerger_to: parent.demerger_to, effective: parent.effective },
  { ...row("Zenith Brands", "Consumer", "1.1", "1.1", "0.0", "renamed", false), was_name: "Zenith Foods" },
];
fxRenamedDemerged.funds[0].sector_table.rows = [];
fxRenamedDemerged.funds[0].trends = { steady: null, newest: null };
fxRenamedDemerged.funds[0].exposure_banner = null;

export const fxDebtInTop3: FundXray = { ...structuredClone(fxEquityDefault), skipped_debt: { scheme_id: "delta", name: "Delta Short Duration", value: "610000", rank: 3 } };
export const fxLoading: Load<FundXray> = { status: "loading", data: null, retry: () => {} };
