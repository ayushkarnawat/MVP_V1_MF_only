import { adminFetch } from "../../lib/adminApi";

// Tax D3: GET /tax-rules/page and POST /tax-rules/{year}/{version}/change (Owner only).
export interface TaxRuleRow {
  tax_class: string;
  bought_from: string | null;
  bought_before: string | null;
  label: string;
  long_term_after_months: number | null;
  stcg_rate: string | null;
  ltcg_rate: string | null;
  exemption_amount: string | null;
  grandfather_date: string | null;
  surcharge_cap: string | null;
  cess: string | null;
  stt_rate: string | null;
  stamp_duty_rate: string | null;
  elss_lock_in_years: number | null;
  stcg_section: string | null;
  ltcg_section: string | null;
  slab_choices: unknown;
  surcharge_bands: unknown;
}
export interface TaxRuleVersion {
  tax_year: string;
  version_no: number;
  version_label: string;
  status: string;
  effective_from: string;
  effective_to: string | null;
  approval_note: string | null;
  changed_by_owner: boolean;
  change_reason: string | null;
  drafted_by_name: string | null;
  approved_by_name: string | null;
  activated_by_name: string | null;
  activated_on: string | null;
  rows: TaxRuleRow[];
}
export interface TaxRulesPageData {
  can_edit: boolean;
  editable_fields: string[];
  earliest_effective_from: string | null;
  versions: TaxRuleVersion[];
}
export type RuleValue = string | number | null;
export interface RuleChange {
  tax_class: string;
  bought_from: string | null;
  bought_before: string | null;
  values: Record<string, RuleValue>;
}
export interface ChangeResult { tax_year: string; version_no: number; version_label: string }

export const PERCENT_FIELDS: ReadonlySet<string> = new Set(["stcg_rate", "ltcg_rate", "surcharge_cap", "cess", "stt_rate", "stamp_duty_rate"]);
export const WHOLE_FIELDS: ReadonlySet<string> = new Set(["long_term_after_months", "elss_lock_in_years"]);
export const DATE_FIELDS: ReadonlySet<string> = new Set(["grandfather_date"]);
export const TEXT_FIELDS: ReadonlySet<string> = new Set(["stcg_section", "ltcg_section"]);

const DECIMAL = /^\d+(\.\d+)?$/;

// Decimal-string arithmetic only (no float parsing): "0.125000" -> "12.5" (per cent).
export function fractionToPercent(value: string | null): string {
  if (value === null || !DECIMAL.test(value)) return "";
  const [whole, frac = ""] = value.split(".");
  const padded = frac.padEnd(2, "0");
  const intPart = `${whole}${padded.slice(0, 2)}`.replace(/^0+(?=\d)/, "");
  const rest = padded.slice(2).replace(/0+$/, "");
  return `${intPart}${rest ? `.${rest}` : ""}`;
}
// "12.5" (per cent) -> "0.125"; null when the text is not a plain decimal.
export function percentToFraction(value: string): string | null {
  const text = value.trim();
  if (!DECIMAL.test(text)) return null;
  const [whole, frac = ""] = text.split(".");
  const digits = `${whole}${frac}`;
  const point = whole.length - 2;
  const head = point <= 0 ? "0" : digits.slice(0, point).replace(/^0+(?=\d)/, "");
  const tail = (point <= 0 ? "0".repeat(-point) + digits : digits.slice(point)).replace(/0+$/, "");
  return tail ? `${head}.${tail}` : head;
}
export function rateLabel(value: string | null): string {
  const percent = fractionToPercent(value);
  return percent ? `${percent}%` : "—";
}
// "125000.00" -> "₹1,25,000" (Indian grouping, whole rupees as stored).
export function rupeeLabel(value: string | null): string {
  if (value === null || !DECIMAL.test(value)) return "—";
  const whole = value.split(".")[0].replace(/^0+(?=\d)/, "");
  if (whole === "0") return "—";
  const last3 = whole.slice(-3);
  const head = whole.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `₹${head ? `${head},` : ""}${last3}`;
}
// The text an input box starts with for a stored value.
export function inputText(field: string, value: unknown): string {
  if (value === null || value === undefined) return "";
  if (PERCENT_FIELDS.has(field)) return fractionToPercent(String(value));
  if (field === "exemption_amount") return String(value).replace(/\.0+$/, "");
  return String(value);
}
// The value sent for an input box; undefined when the text is not valid for the field.
export function sentValue(field: string, text: string): RuleValue | undefined {
  const trimmed = text.trim();
  if (!trimmed) return null;
  if (PERCENT_FIELDS.has(field)) return percentToFraction(trimmed) ?? undefined;
  if (WHOLE_FIELDS.has(field)) return /^\d+$/.test(trimmed) ? Number(trimmed) : undefined;
  if (field === "exemption_amount") return DECIMAL.test(trimmed) ? trimmed : undefined;
  if (DATE_FIELDS.has(field)) return /^\d{4}-\d{2}-\d{2}$/.test(trimmed) ? trimmed : undefined;
  return trimmed;
}

export function fetchTaxRulesPage(): Promise<TaxRulesPageData> {
  return adminFetch<TaxRulesPageData>("/tax-rules/page");
}
function versionPath(version: Pick<TaxRuleVersion, "tax_year" | "version_no">): string {
  return `/tax-rules/${encodeURIComponent(version.tax_year)}/${encodeURIComponent(String(version.version_no))}`;
}
export function changeTaxRules(
  version: Pick<TaxRuleVersion, "tax_year" | "version_no">,
  body: { changes: RuleChange[]; effective_from: string; reason: string },
): Promise<ChangeResult> {
  return adminFetch<ChangeResult>(`${versionPath(version)}/change`, { method: "POST", body: JSON.stringify(body) });
}
export function approveTaxRules(version: Pick<TaxRuleVersion, "tax_year" | "version_no">, reason: string): Promise<void> {
  return adminFetch(`${versionPath(version)}/approve`, { method: "POST", body: JSON.stringify({ reason }) });
}
// The backend's send-back body field is `note`.
export function sendBackTaxRules(version: Pick<TaxRuleVersion, "tax_year" | "version_no">, note: string): Promise<void> {
  return adminFetch(`${versionPath(version)}/send-back`, { method: "POST", body: JSON.stringify({ note }) });
}
