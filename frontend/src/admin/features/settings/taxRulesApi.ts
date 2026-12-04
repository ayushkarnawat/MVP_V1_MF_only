import { adminFetch } from "../../lib/adminApi";
import { taxRulesCopy as copy } from "./taxRulesCopy";
// `id` is "<tax_year>/<version_no>", e.g. "2026-27/2": the backend addresses a version by both.
export interface TaxRulesData { available: boolean; id: string; drafted_by: string; tax_year: string; rows: string[][]; status: "draft" | "not_available"; case_count: number; cases_pass: boolean }

// Backend shapes (GET /tax-rules?tax_year=, GET /tax-rules/{year}/{version}/case-suite).
interface RuleValues { tax_class: string; long_term_after_months: number | null; stcg_rate: string | null; ltcg_rate: string | null; exemption_amount: string | null }
interface TaxVersion { tax_year: string; version_no: number; status: string; drafted_by: string | null; rows: RuleValues[] }
interface CaseResult { passed: boolean }

const NOT_AVAILABLE: TaxRulesData = { available: false, id: "", drafted_by: "", tax_year: "", rows: [], status: "not_available", case_count: 0, cases_pass: false };

// Indian tax year (April to March) containing `now`, in IST, as "2026-27".
export function taxYearOf(now: Date): string {
  const ist = new Date(now.getTime() + 330 * 60_000);
  const start = ist.getUTCMonth() >= 3 ? ist.getUTCFullYear() : ist.getUTCFullYear() - 1;
  return `${start}-${String((start + 1) % 100).padStart(2, "0")}`;
}
function previousTaxYear(year: string): string {
  const start = Number(year.slice(0, 4)) - 1;
  return `${start}-${String((start + 1) % 100).padStart(2, "0")}`;
}
// Decimal-string arithmetic only (no float parsing): "0.125" -> "12.5%".
export function rateLabel(value: string | null): string {
  if (value === null || !/^\d+(\.\d+)?$/.test(value)) return copy.NEW_none;
  const [whole, frac = ""] = value.split(".");
  const padded = frac.padEnd(2, "0");
  const intPart = `${whole}${padded.slice(0, 2)}`.replace(/^0+(?=\d)/, "");
  const rest = padded.slice(2).replace(/0+$/, "");
  return `${intPart}${rest ? `.${rest}` : ""}%`;
}
// "125000.00" -> "₹1,25,000" (Indian grouping, whole rupees as stored).
export function rupeeLabel(value: string | null): string {
  if (value === null || !/^\d+(\.\d+)?$/.test(value)) return copy.NEW_none;
  const whole = value.split(".")[0].replace(/^0+(?=\d)/, "");
  if (whole === "0") return copy.NEW_none;
  const last3 = whole.slice(-3);
  const head = whole.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `₹${head ? `${head},` : ""}${last3}`;
}
function toRow(rule: RuleValues): string[] {
  return [
    copy.NEW_classLabels[rule.tax_class] ?? rule.tax_class,
    rule.long_term_after_months ? `${rule.long_term_after_months} ${copy.NEW_months}` : copy.NEW_none,
    rateLabel(rule.stcg_rate),
    rateLabel(rule.ltcg_rate),
    rupeeLabel(rule.exemption_amount),
    copy.NEW_none, // "Change" against the active version is not computed here.
  ];
}
function versionPath(id: string): string {
  const [year, version] = id.split("/");
  return `/tax-rules/${encodeURIComponent(year ?? "")}/${encodeURIComponent(version ?? "")}`;
}

// Shows the newest draft (the version waiting for the CA) of the current tax year, or
// of the previous year when the current year has no versions yet.
export async function fetchTaxRules(now: Date = new Date()): Promise<TaxRulesData> {
  let year = taxYearOf(now);
  let versions = await adminFetch<TaxVersion[]>(`/tax-rules?tax_year=${encodeURIComponent(year)}`);
  if (versions.length === 0) {
    year = previousTaxYear(year);
    versions = await adminFetch<TaxVersion[]>(`/tax-rules?tax_year=${encodeURIComponent(year)}`);
  }
  const draft = versions.filter(v => v.status === "draft").sort((a, b) => b.version_no - a.version_no)[0];
  if (!draft) return NOT_AVAILABLE;
  const id = `${draft.tax_year}/${draft.version_no}`;
  const cases = await adminFetch<CaseResult[]>(`${versionPath(id)}/case-suite`).catch((): CaseResult[] => []);
  return {
    available: true, id, drafted_by: draft.drafted_by ?? "", tax_year: draft.tax_year, status: "draft",
    rows: draft.rows.map(toRow), case_count: cases.length, cases_pass: cases.length > 0 && cases.every(c => c.passed),
  };
}
export function approveTaxRules(id: string, reason: string): Promise<void> { return adminFetch(`${versionPath(id)}/approve`, { method: "POST", body: JSON.stringify({ reason }) }); }
// The backend's send-back body field is `note`.
export function sendBackTaxRules(id: string, note: string): Promise<void> { return adminFetch(`${versionPath(id)}/send-back`, { method: "POST", body: JSON.stringify({ note }) }); }
