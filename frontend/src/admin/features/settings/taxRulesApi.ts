import { adminFetch } from "../../lib/adminApi";
export interface TaxRulesData { available: boolean; id: string; drafted_by: string; tax_year: string; rows: string[][]; status: "draft" | "not_available"; case_count: number; cases_pass: boolean }
export function fetchTaxRules(): Promise<TaxRulesData> { return adminFetch("/tax-rules"); }
export function approveTaxRules(id: string, reason: string): Promise<void> { return adminFetch(`/tax-rules/${encodeURIComponent(id)}/approve`, { method: "POST", body: JSON.stringify({ reason }) }); }
export function sendBackTaxRules(id: string, reason: string): Promise<void> { return adminFetch(`/tax-rules/${encodeURIComponent(id)}/send-back`, { method: "POST", body: JSON.stringify({ reason }) }); }
