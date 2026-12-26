import { expect, it } from "vitest";
import { ADMIN_NAV, visibleNav } from "./adminNav";
import type { AdminMe } from "./adminTypes";
import ownerMe from "../fixtures/wire/admin_me.json";

const staff: AdminMe = { id: "staff-1", name: "Alpha", email: "alpha@example.test", role: "support", permissions: ["today.view", "system.view", "jobs.view", "users.support", "privacy.manage"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: false } };
it("nav lists twenty modules in order", () => {
  expect(ADMIN_NAV.map(n => n.label)).toEqual(["Today", "Jobs & schedules", "Stored results", "Data pipelines", "Imports & data quality", "Source checks", "Rule radar", "Rules & settings", "Tax rules", "Reference data", "Feature flags", "Users & support", "Privacy requests", "Email & messages", "MF Central", "Page speed", "System", "Content & consents", "Scorer review", "Admins & audit"]);
  expect(ADMIN_NAV.map(n => n.route)).toEqual(["/admin", "/admin/jobs", "/admin/results", "/admin/pipelines", "/admin/imports", "/admin/sources", "/admin/radar", "/admin/settings", "/admin/tax-rules", "/admin/reference", "/admin/flags", "/admin/users", "/admin/privacy", "/admin/email", "/admin/mf-central", "/admin/speed", "/admin/system", "/admin/content", "/admin/scorer-review", "/admin/audit"]);
});
// Rule radar joins this list when run 5 adds its permissions to the server and the sample.
it("an Owner with the real /me sample sees every built page including Data pipelines", () => {
  expect(visibleNav(ownerMe as AdminMe).map(n => n.label)).toEqual(["Today", "Jobs & schedules", "Stored results", "Data pipelines", "Imports & data quality", "Source checks", "Rules & settings", "Tax rules", "Reference data", "Feature flags", "Users & support", "Privacy requests", "Email & messages", "MF Central", "Page speed", "System", "Content & consents", "Scorer review", "Admins & audit"]);
});
it("every admin role sees Tax rules (read-only unless Owner)", () => {
  for (const role of ["owner", "ops", "support", "reviewer"] as const) expect(visibleNav({ ...staff, role, permissions: [] }).map(n => n.id)).toContain("tax-rules");
});
it("support does not see Rules & settings", () => expect(visibleNav(staff).map(n => n.id)).not.toContain("settings"));
it("Reviewer sees only Rules & settings, Tax rules and Reference data", () => expect(visibleNav({ ...staff, role: "reviewer", permissions: ["taxrules.approve", "refdata.taxclass"] }).map(n => n.id)).toEqual(["settings", "tax-rules", "reference"]));
it("MF Central hidden until the flag is on", () => {
  const granted = { ...staff, permissions: ADMIN_NAV.map(n => n.permission) };
  expect(visibleNav(granted).map(n => n.id)).not.toContain("mf-central");
  expect(visibleNav({ ...granted, features: { mfcentral: true } }).map(n => n.id)).toContain("mf-central");
});
it.each([
  ["owner", ["system.view", "users.support", "settings.draft", "refdata.edit"], ["sources", "email", "mf-central", "content"]],
  ["ops", ["system.view", "users.support", "settings.draft", "refdata.edit"], ["sources", "email", "mf-central", "content"]],
  ["support", ["system.view", "users.support"], ["sources", "email"]],
  ["reviewer", ["taxrules.approve", "refdata.taxclass"], []],
] as const)("uses the clarified Sources, Email, MF Central and Content permissions for %s", (role, permissions, expected) => {
  const modules = visibleNav({ ...staff, role, permissions: [...permissions], features: { mfcentral: true } });
  expect(modules.filter(item => ["sources", "email", "mf-central", "content"].includes(item.id)).map(item => item.id)).toEqual(expected);
});
