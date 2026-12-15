// fix/admin-rc7: the top search box had no behaviour at all (typing and Enter did nothing). It now
// finds admin pages by name or by a word people use for them, settings by key, fund houses from the
// escalation directory, and user accounts (the backend /search route). Pure matching lives here so it
// can be tested without the DOM.
import type { UserHit } from "../lib/adminModulesTypes";
import type { ADMIN_NAV } from "../lib/adminNav";

export type SearchGroup = "Pages" | "Settings" | "Fund houses" | "Users";
export interface SearchResult { group: SearchGroup; label: string; hint?: string; to: string }

type NavEntry = (typeof ADMIN_NAV)[number];

// Words people type for a page that are not in its menu label.
const PAGE_WORDS: Record<string, string[]> = {
  today: ["home", "dashboard", "overview"],
  jobs: ["jobs", "schedules", "cron", "runs", "run now"],
  results: ["results", "rebuild", "recompute", "analytics"],
  imports: ["imports", "import", "data quality", "cas", "queue"],
  sources: ["sources", "source checks", "urls", "links"],
  settings: ["settings", "rules", "setting", "tax rules", "explore", "keys", "edit settings"],
  reference: ["reference", "escalation", "exit loads", "sebi", "arn", "fund houses", "amc", "contacts"],
  flags: ["flags", "feature flags", "switches", "toggles"],
  users: ["users", "user", "support", "accounts", "account", "customers", "investors"],
  privacy: ["privacy", "dpdp", "erasure", "data requests", "grievance"],
  email: ["email", "emails", "messages", "banner", "suppressions", "bounces"],
  "mf-central": ["mf central", "mfc", "mfcentral", "quota"],
  system: ["system", "server", "disk", "backup", "secrets", "memory", "version"],
  content: ["content", "consent", "consents", "vault", "legal", "publish", "tutorials", "email templates", "texts"],
  audit: ["audit", "audit log", "admins", "staff", "log"],
};

export function normalise(query: string): string {
  return query.toLowerCase().replace(/&/g, " ").replace(/\s+/g, " ").trim();
}

export function matchPages(nav: readonly NavEntry[], query: string): SearchResult[] {
  const q = normalise(query);
  if (!q) return [];
  const scored = nav.map((entry) => {
    const label = normalise(entry.label);
    const words = PAGE_WORDS[entry.id] ?? [];
    let score = 0;
    if (label === q || words.includes(q)) score = 3;
    else if (label.split(" ").some((part) => part.startsWith(q)) || words.some((word) => word.startsWith(q))) score = 2;
    else if (label.includes(q) || words.some((word) => word.includes(q)) || (q.length >= 4 && words.some((word) => q.includes(word)))) score = 1;
    return { entry, score };
  });
  return scored.filter((row) => row.score > 0).sort((a, b) => b.score - a.score)
    .map(({ entry }) => ({ group: "Pages" as const, label: entry.label, hint: "Page", to: entry.route }));
}

export function matchSettings(keys: readonly string[], query: string, limit = 6): SearchResult[] {
  const q = normalise(query).replace(/\s/g, "");
  if (q.length < 2) return [];
  return keys.filter((key) => key.toLowerCase().includes(q)).slice(0, limit)
    .map((key) => ({ group: "Settings" as const, label: key, hint: "Setting", to: `/admin/settings?key=${encodeURIComponent(key)}` }));
}

export function matchFundHouses(names: readonly string[], query: string, limit = 5): SearchResult[] {
  const q = normalise(query);
  if (q.length < 2) return [];
  return [...new Set(names)].filter((name) => name.toLowerCase().includes(q)).slice(0, limit)
    .map((name) => ({ group: "Fund houses" as const, label: name, hint: "Reference data", to: "/admin/reference" }));
}

export function userResults(hits: readonly UserHit[]): SearchResult[] {
  return hits.slice(0, 6).map((hit) => ({
    group: "Users" as const,
    label: hit.email_masked ?? `Phone ending ${hit.phone_last4}`,
    hint: `Phone ending ${hit.phone_last4} · ID ${hit.id_short}`,
    to: `/admin/users/${encodeURIComponent(hit.account_id)}`,
  }));
}
