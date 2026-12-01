import type { AdminMe } from "../../lib/adminTypes";
import type { AuditFilter, AuditResponse, ChainReport } from "./auditApi";

export const AUDIT_NOW = "2026-11-30T03:42:00Z";
export const AUDIT_DEFAULT_FILTER: AuditFilter = { since: "2026-11-01", until: "2026-11-30" };
export const auditMockup: AuditResponse = {
  rows: [
    { id: 1284, at: "2026-11-30T03:34:00Z", who: "Ayush K.", role: "owner", module: "Rules", action_text: "Scheduled xray.change_pct", before_after: "0.25 → 0.20 from 1 Jan", reason: '"Fewer tiny changes in X-Ray"' },
    { id: 1283, at: "2026-11-29T13:10:00Z", who: "N. R.", role: "ops", module: "Data pipelines", action_text: "Committed ICICI Oct factsheet", before_after: "— → 60 schemes", reason: '"Monthly by-hand"' },
    { id: 1282, at: "2026-11-29T13:12:00Z", who: "N. R.", role: "ops", module: "Data pipelines", action_text: "Undid Kotak Oct portfolio", before_after: "58 rows → removed", reason: '"Wrong month in file"' },
    { id: 1281, at: "2026-11-29T05:45:00Z", who: "S. M.", role: "support", module: "Users", action_text: "Break-glass, 30 min", before_after: "—", reason: '"SUP-1179 value mismatch"' },
    { id: 1280, at: "2026-11-28T10:32:00Z", who: "Ayush K.", role: "owner", module: "Flags", action_text: "Tutorial links on (staging)", before_after: "off → on", reason: '"Videos ready for QA"' },
    { id: 1279, at: "2026-11-28T03:25:00Z", who: "— system", role: null, module: "Sign-in", action_text: "Locked after 5 wrong codes", before_after: "—", reason: "IP 49.36.•.•" },
  ], total: 1284, next: "1279",
};
export const auditChainValid: ChainReport = { ok: true, checked: 1284, first_bad_id: null, head_id: 1284, head_hash: null };
export const auditChainBroken: ChainReport = { ...auditChainValid, ok: false, first_bad_id: 417 };
export const auditEmpty: AuditResponse = { rows: [], total: 0, next: null };
export const auditLoading: null = null;
export const idleWarning: AdminMe = {
  id: "admin-alpha", name: "Ayush K.", email: "alpha@example.test", role: "owner",
  permissions: ["audit.view", "audit.export"], environment: "staging",
  idle_seconds_left: 120, session_seconds_left: 28000, features: { mfcentral: false },
};
