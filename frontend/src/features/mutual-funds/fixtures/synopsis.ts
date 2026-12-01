import type { FigureBasis, FundWeight, SynopsisOut } from "../types";

export interface SynopsisFixture {
  data: SynopsisOut;
  status: "data";
  scopeName: string;
  isMemberScope: boolean;
  flagOn: boolean;
}
export interface SynopsisBandFixture {
  data: SynopsisOut | null;
  status: "data" | "loading" | "error";
  scopeName: string;
  isMemberScope: boolean;
  flagOn: boolean;
}
const basis: FigureBasis = { method: "Current valued holdings, grouped by ISIN", source: "holdings", as_of: "2026-11-25" };
const disclosures: FigureBasis = { method: "Published fund holdings, weighted by current value", source: "disclosures", as_of: "2026-10-31" };
const count = (value: number) => ({ ...basis, value });
const fund = (scheme_id: string, fund_name: string, value: string, pct: string, member_names = ["Rahul"]): FundWeight => ({ ...basis, scheme_id, fund_name, value, pct, member_names });
const ranked = (name: string, value: string, pct: string, bar_pct: string) => ({ ...basis, name, value, pct, bar_pct });
const weights = [
  fund("alpha", "Alpha Flexi Cap Fund", "1124500", "23.1", ["Rahul", "Priya"]),
  fund("beacon", "Beacon Large Cap Fund", "860200", "17.7"),
  fund("crest", "Crest Mid Cap Fund", "787000", "16.2"),
  fund("delta", "Delta Short Duration Fund", "690000", "14.2"),
  fund("echo", "Echo ELSS Tax Saver Fund", "651000", "13.4"),
  fund("foxtrot", "Foxtrot Gold Fund", "554800", "11.4"),
  fund("theta", "Theta Small Cap Fund", "88400", "1.8"),
  fund("zeta", "Zeta Liquid Fund", "61300", "1.3", ["Asha"]),
  fund("kappa", "Kappa Banking & PSU Debt Fund", "43800", "0.9", ["Priya"]),
];
const members = [
  { ...basis, member_id: "rahul", name: "Rahul", value: "2821000", pct: "58", selected: false },
  { ...basis, member_id: "priya", name: "Priya", value: "1507000", pct: "31", selected: false },
  { ...basis, member_id: "asha", name: "Asha", value: "534000", pct: "11", selected: false },
];
const family: SynopsisOut = {
  plan_split: { direct: { value: "3792360", pct: "78" }, regular: { value: "1069640", pct: "22" }, unclassified: { value: "0", pct: "0" } },
  sips: { active_count: 5, monthly_total: "42000" },
  unique_funds: count(9), folio_count: count(12), fund_house_count: count(6), member_count: count(3),
  top_amcs: [ranked("Alpha Mutual Fund", "1653080", "34", "100"), ranked("Beacon Mutual Fund", "1069640", "22", "64.7059"), ranked("Crest Mutual Fund", "729300", "15", "44.1176")],
  top_stocks: { items: [
    { ...ranked("HDFC Bank", "296582", "6.1", "100"), ...disclosures },
    { ...ranked("ICICI Bank", "233376", "4.8", "78.6885"), ...disclosures },
    { ...ranked("Reliance Industries", "204204", "4.2", "68.8525"), ...disclosures },
  ], coverage_pct: "92", coverage_low: false, unpublished_fund_count: 0 },
  largest_fund: { ...weights[0], member_names: ["Rahul", "Priya"], folio_count: 3, is_only_fund: false },
  asset_mix: { ...disclosures, items: [
    { ...disclosures, key: "equity", value: "3500640", pct: "72" },
    { ...disclosures, key: "debt", value: "1021020", pct: "21" },
    { ...disclosures, key: "gold", value: "194480", pct: "4" },
    { ...disclosures, key: "others", value: "145860", pct: "3" },
  ] },
  member_shares: members, selected_member_id: null,
  small_holdings: { ...basis, line_pct: "2", items: weights.slice(6), weights, smallest: weights[8], total_value: "193500", total_pct: "4.0" },
  sources: [{ source: "cas", member_names: ["Rahul", "Priya", "Asha"], as_of: "2026-10-31" }], stale: [],
};
function fixture(data: SynopsisOut, scopeName = "Sharma family", flagOn = false): SynopsisFixture {
  return { data, scopeName, status: "data", isMemberScope: scopeName !== "Sharma family", flagOn };
}
function select(data: SynopsisOut, memberId: string): SynopsisOut {
  return { ...data, selected_member_id: memberId, member_shares: members.map(member => ({ ...member, selected: member.member_id === memberId })) };
}
// OV 1. All people and holdings in these fixtures are fictitious.
export const familyView = fixture(family);
// OV 2. The band opens the full-list panel after pressing +1 more.
export const fullList = fixture(structuredClone(family));
const priyaWeights = [
  fund("crest", "Crest Mid Cap Fund", "497000", "33.0"),
  fund("priya-debt", "Delta Short Duration Fund", "452100", "30.0"),
  fund("alpha", "Alpha Flexi Cap Fund", "318287", "21.1"),
  fund("priya-smallest", "Delta Large & Mid Cap Fund", "239613", "15.9"),
].map(row => ({ ...row, member_names: ["Priya"] }));
const priya = select({ ...structuredClone(family),
  plan_split: { direct: { value: "1507000", pct: "100" }, regular: { value: "0", pct: "0" }, unclassified: { value: "0", pct: "0" } },
  sips: { active_count: 2, monthly_total: "15000" },
  unique_funds: count(4), folio_count: count(3), fund_house_count: count(3), member_count: count(1),
  largest_fund: { ...priyaWeights[0], member_names: ["Priya"], folio_count: 1, is_only_fund: false },
  top_amcs: [ranked("Delta Mutual Fund", "723360", "48", "100"), ranked("Crest Mutual Fund", "497310", "33", "68.75"), ranked("Alpha Mutual Fund", "286330", "19", "39.5833")],
  top_stocks: { items: [ranked("HDFC Bank", "66308", "4.4", "100"), ranked("Persistent Systems", "46717", "3.1", "70.4545"), ranked("ICICI Bank", "43703", "2.9", "65.9091")].map(row => ({ ...row, ...disclosures })), coverage_pct: "95", coverage_low: false, unpublished_fund_count: 0 },
  asset_mix: { ...disclosures, items: [{ ...disclosures, key: "equity", value: "919270", pct: "61" }, { ...disclosures, key: "debt", value: "587730", pct: "39" }] },
  small_holdings: { ...basis, line_pct: "2", items: [], weights: priyaWeights, smallest: priyaWeights[3], total_value: "0", total_pct: "0" },
  sources: [{ source: "cas", member_names: ["Priya"], as_of: "2026-10-31" }],
}, "priya");
// OV 3, 4, 5.
export const onePriya = fixture(priya, "Priya Sharma");
export const casAndMfCentral = fixture({ ...structuredClone(family), sources: [{ source: "cas", member_names: ["Rahul", "Asha"], as_of: "2026-10-31" }, { source: "mfcentral", member_names: ["Priya"], as_of: "2026-11-28" }] }, "Sharma family", true);
export const priyaMfCentralOnly = fixture({ ...structuredClone(priya), sources: [{ source: "mfcentral", member_names: ["Priya"], as_of: "2026-11-28" }] }, "Priya Sharma", true);
// OV 6, 7.
export const staleAsha = fixture({ ...structuredClone(family), stale: [{ member_id: "asha", name: "Asha Sharma", days: 57, last_date: "2026-09-29" }] });
export const lowCoverage = fixture({ ...structuredClone(family), top_stocks: { ...family.top_stocks!, coverage_pct: "61", coverage_low: true, unpublished_fund_count: 3 } });
const rahulWeights = [fund("alpha", "Alpha Flexi Cap Fund", "860200", "30.5"), fund("beacon", "Beacon Large Cap Fund", "705250", "25"), fund("crest", "Crest Mid Cap Fund", "564200", "20"), fund("delta", "Delta Short Duration Fund", "423150", "15"), fund("foxtrot", "Foxtrot Gold Fund", "180749", "6.4"), fund("echo", "Echo ELSS Tax Saver Fund", "87451", "3.1")];
// OV 8.
export const noSmallRahul = fixture(select({ ...structuredClone(family),
  plan_split: { direct: { value: "1974700", pct: "70" }, regular: { value: "846300", pct: "30" }, unclassified: { value: "0", pct: "0" } },
  sips: { active_count: 3, monthly_total: "27000" },
  unique_funds: count(6), folio_count: count(8), fund_house_count: count(5), member_count: count(1),
  largest_fund: { ...rahulWeights[0], member_names: ["Rahul"], folio_count: 2, is_only_fund: false },
  top_amcs: [ranked("Alpha Mutual Fund", "1071980", "38", "100"), ranked("Beacon Mutual Fund", "846300", "30", "78.9474"), ranked("Echo Mutual Fund", "451360", "16", "42.1053")],
  top_stocks: { items: [ranked("HDFC Bank", "197470", "7.0", "100"), ranked("ICICI Bank", "149513", "5.3", "75.7143"), ranked("Reliance Industries", "138229", "4.9", "70")].map(row => ({ ...row, ...disclosures })), coverage_pct: "93", coverage_low: false, unpublished_fund_count: 0 },
  asset_mix: { ...disclosures, items: [{ ...disclosures, key: "equity", value: "2228590", pct: "79" }, { ...disclosures, key: "debt", value: "338520", pct: "12" }, { ...disclosures, key: "gold", value: "197470", pct: "7" }, { ...disclosures, key: "others", value: "56420", pct: "2" }] },
  small_holdings: { ...basis, line_pct: "2", items: [], weights: rahulWeights, smallest: rahulWeights[5], total_value: "0", total_pct: "0" },
  sources: [{ source: "cas", member_names: ["Rahul"], as_of: "2026-10-31" }],
}, "rahul"), "Rahul Sharma");
const ashaFund = fund("zeta", "Zeta Liquid Fund", "534000", "100", ["Asha"]);
// OV 9.
export const singleFundAsha = fixture(select({ ...structuredClone(family),
  plan_split: { direct: { value: "534000", pct: "100" }, regular: { value: "0", pct: "0" }, unclassified: { value: "0", pct: "0" } },
  sips: { active_count: 0, monthly_total: "0" },
  unique_funds: count(1), folio_count: count(1), fund_house_count: count(1), member_count: count(1),
  largest_fund: { ...ashaFund, member_names: ["Asha"], folio_count: 1, is_only_fund: true },
  top_amcs: [ranked("Zeta Mutual Fund", "534000", "100", "100")], top_stocks: null,
  asset_mix: { ...disclosures, items: [{ ...disclosures, key: "debt", value: "534000", pct: "100" }] },
  small_holdings: { ...basis, line_pct: "2", items: [], weights: [ashaFund], smallest: ashaFund, total_value: "0", total_pct: "0" },
  sources: [{ source: "cas", member_names: ["Asha"], as_of: "2026-10-31" }],
}, "asha"), "Asha Sharma");
// OV 10, 11, 12.
export const loading = { ...familyView, data: null, status: "loading" } satisfies SynopsisBandFixture;
export const meeraNoStatements = { member: { id: "meera", name: "Meera Sharma", has_statements: false }, scopeName: "Meera Sharma", isMemberScope: true, flagOn: false, data: null };
export const bottomOfPage = fixture(structuredClone(family));
