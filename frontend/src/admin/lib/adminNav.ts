import type { AdminMe } from "./adminTypes";
import { can } from "./permissions";

export const ADMIN_NAV: readonly { id: string; label: string; route: string; icon: string; permission: string }[] = [
  { id: "today", label: "Today", route: "/admin", icon: "LayoutDashboard", permission: "today.view" },
  { id: "jobs", label: "Jobs & schedules", route: "/admin/jobs", icon: "Clock", permission: "jobs.view" },
  { id: "results", label: "Stored results", route: "/admin/results", icon: "Archive", permission: "results.rebuild" },
  { id: "pipelines", label: "Data pipelines", route: "/admin/pipelines", icon: "Workflow", permission: "pipelines.run" },
  { id: "imports", label: "Imports & data quality", route: "/admin/imports", icon: "FileCheck", permission: "dataquality.run" },
  { id: "sources", label: "Source checks", route: "/admin/sources", icon: "ScanSearch", permission: "system.view" },
  { id: "radar", label: "Rule radar", route: "/admin/radar", icon: "Bell", permission: "radar.view" },
  { id: "mira", label: "Mira", route: "/admin/mira", icon: "Sparkles", permission: "mira.view" },
  { id: "settings", label: "Rules & settings", route: "/admin/settings", icon: "SlidersHorizontal", permission: "settings.draft" },
  // Tax D3: every admin role can read the tax rules; only an Owner can change them.
  { id: "tax-rules", label: "Tax rules", route: "/admin/tax-rules", icon: "Percent", permission: "taxrules.edit" },
  { id: "reference", label: "Reference data", route: "/admin/reference", icon: "Database", permission: "refdata.edit" },
  { id: "flags", label: "Feature flags", route: "/admin/flags", icon: "Flag", permission: "flags.edit_staging" },
  { id: "users", label: "Users & support", route: "/admin/users", icon: "Users", permission: "users.support" },
  { id: "privacy", label: "Privacy requests", route: "/admin/privacy", icon: "Shield", permission: "privacy.manage" },
  { id: "email", label: "Email & messages", route: "/admin/email", icon: "Mail", permission: "users.support" },
  { id: "mf-central", label: "MF Central", route: "/admin/mf-central", icon: "Network", permission: "settings.draft" },
  { id: "speed", label: "Page speed", route: "/admin/speed", icon: "Gauge", permission: "system.view" },
  { id: "system", label: "System", route: "/admin/system", icon: "Server", permission: "system.view" },
  { id: "content", label: "Content & consents", route: "/admin/content", icon: "FileText", permission: "refdata.edit" },
  { id: "scorer-review", label: "Scorer review", route: "/admin/scorer-review", icon: "Gauge", permission: "scorer.review" },
  { id: "audit", label: "Admins & audit", route: "/admin/audit", icon: "ScrollText", permission: "audit.view" },
];
export const UNBUILT_MODULES: ReadonlySet<string> = new Set();

export function visibleNav(me: AdminMe): typeof ADMIN_NAV[number][] {
  return ADMIN_NAV.filter(entry => {
    if (UNBUILT_MODULES.has(entry.id)) return false;
    if (entry.id === "mf-central" && !me.features.mfcentral) return false;
    if (entry.id === "tax-rules") return true;
    return can(me, entry.permission)
      || (entry.id === "settings" && ["settings.approve", "taxrules.draft", "taxrules.approve", "taxrules.activate"].some(permission => can(me, permission)))
      || (entry.id === "reference" && can(me, "refdata.taxclass"))
      || (entry.id === "flags" && can(me, "flags.edit_production"))
      || (entry.id === "audit" && can(me, "admins.manage"));
  });
}
