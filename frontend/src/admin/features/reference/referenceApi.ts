import { adminFetch } from "../../lib/adminApi";
import type { ReferenceTab } from "../../lib/adminModulesTypes";
import type { ClassChangedRow, ClassOverrideRow } from "./debtTypes";

export function fetchClassesChanged(since?: string): Promise<ClassChangedRow[]> {
  const query = since ? `?${new URLSearchParams({ since })}` : "";
  return adminFetch<ClassChangedRow[]>(`/reference/classes_changed${query}`);
}

export function fetchClassOverrides(): Promise<ClassOverrideRow[]> {
  return adminFetch<ClassOverrideRow[]>("/reference/class_overrides");
}
export interface ReferenceEntry {
  id: string; kind: string; name: string; fetched_value: string; source_label: string; source_url: string; status: string;
  /** Escalation rows carry their own old and fetched contact values (the panel compares them). */
  current_email?: string; fetched_email?: string; phone?: string;
}
export interface ReferenceData { tab: ReferenceTab; rows: ReferenceEntry[]; selected_id: string; current_email: string; fetched_email: string; phone: string }

type WireRow = Record<string, unknown>;
const text = (value: unknown) => (value === null || value === undefined || value === "" ? "—" : String(value));
const host = (url: unknown) => { try { return new URL(String(url)).hostname; } catch { return text(url); } };
const ESCALATION_STATUS: Record<string, string> = { draft: "New, to verify", changed: "Changed, to verify", verified: "Verified" };

// fix/admin-rc6: GET /admin/api/reference/{tab} sends a bare list whose row shape depends on the tab
// (backend services/admin/reference.py rows()); the page expected one {rows, selected_id, ...} wrapper
// and failed on `res.rows[0]`, leaving every tab empty. Each tab's rows are mapped to the table here.
export function toReferenceEntry(tab: ReferenceTab, row: WireRow): ReferenceEntry {
  if (tab === "escalation") {
    const fetched = (row.fetched_value ?? {}) as WireRow;
    const verified = row.status === "verified" && row.verified_on ? `Verified ${String(row.verified_on)}` : undefined;
    return { id: String(row.id), kind: text(row.kind), name: text(row.name), fetched_value: text(fetched.email ?? fetched.phone),
      source_label: host(row.source_url), source_url: String(row.source_url ?? ""),
      status: verified ?? ESCALATION_STATUS[String(row.status)] ?? text(row.status),
      current_email: text(row.email), fetched_email: text(fetched.email), phone: text(fetched.phone ?? row.phone) };
  }
  if (tab === "exit_loads") {
    const value = (row.value ?? {}) as WireRow;
    const load = "none" in value || value.pct === undefined ? "None" : `${String(value.pct)}% within ${String(value.days)} days`;
    return { id: String(row.id), kind: "Exit load", name: text(row.name), fetched_value: load,
      source_label: `from ${text(row.effective_from)}`, source_url: "", status: row.approved_by ? "Verified" : "Waiting for approval" };
  }
  if (tab === "tax_class_overrides") {
    const override = row.tax_class_override;
    return { id: String(row.scheme_id), kind: "Tax class", name: text(row.name), fetched_value: text(override ?? row.tax_class),
      source_label: "—", source_url: "", status: override ? "Overridden" : "Default" };
  }
  if (tab === "sebi_registers") {
    return { id: `${text(row.kind)}-${text(row.reg_no)}`, kind: text(row.kind), name: text(row.name),
      fetched_value: text(row.reg_no), source_label: "SEBI register", source_url: "",
      status: row.valid_to ? `Valid to ${String(row.valid_to)}` : "Valid" };
  }
  return { id: text(row.arn_code), kind: "ARN", name: text(row.distributor_name), fetched_value: text(row.arn_code),
    source_label: "AMFI ARN search", source_url: "", status: text(row.status) };
}

export async function fetchReference(tab: ReferenceTab): Promise<ReferenceData> {
  const rows = await adminFetch<WireRow[]>(`/reference/${tab}`);
  return { tab, rows: (Array.isArray(rows) ? rows : []).map((row) => toReferenceEntry(tab, row)),
    selected_id: "", current_email: "", fetched_email: "", phone: "" };
}
export function verifyReference(id: string, reason: string): Promise<void> { return adminFetch(`/reference/escalation/${encodeURIComponent(id)}/verify`, { method: "POST", body: JSON.stringify({ reason }) }); }
export function keepOldReference(id: string, reason: string): Promise<void> { return adminFetch(`/reference/escalation/${encodeURIComponent(id)}/keep-old`, { method: "POST", body: JSON.stringify({ reason }) }); }
