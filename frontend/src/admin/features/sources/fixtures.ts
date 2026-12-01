import type { AdminMe } from "../../lib/adminTypes";
import type { SourceRow } from "./sourcesApi";
export const sourcesOneMoved: { rows: SourceRow[] } = { rows: [
  { name: "nse-filings", label: "NSE filings", note: "www.nseindia.com/api/…", expected: "200 · JSON · nseindia.com", seen_today: "301 → www.nseindia.in", used_by: "filings-book-value", first_seen: "15 Nov", emailed: "Once · Mon reminder", action: "update" },
  { name: "kfintech-soa", label: "KFintech SOA page", note: "User-facing · Vault › Get statements", expected: "200 · HTML", seen_today: "404", used_by: "Vault R1 links", first_seen: "Today", emailed: "Once, 05:16", action: "acknowledge" },
  { name: "amfi-nav", label: "AMFI NAV file", note: "", expected: "200 · TEXT", seen_today: "Same", used_by: "nav-daily", first_seen: "—", emailed: "—", action: null },
  { name: "mfapi", label: "mfapi.in", note: "", expected: "200 · JSON · keys ok", seen_today: "Same", used_by: "NAV history", first_seen: "—", emailed: "—", action: null },
] };
export const sourcesOps: AdminMe = { id: "ops-alpha", name: "Alpha", email: "alpha@example.test", role: "ops", permissions: ["sources.view", "sources.manage", "jobs.run"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
export const sourcesSupport: AdminMe = { ...sourcesOps, role: "support", permissions: ["sources.view"] };
