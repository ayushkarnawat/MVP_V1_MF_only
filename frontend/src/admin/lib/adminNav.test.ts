import { expect, it } from "vitest";
import { ADMIN_NAV, visibleNav } from "./adminNav";
import type { AdminMe } from "./adminTypes";

const staff: AdminMe = { id: "staff-1", name: "Alpha", email: "alpha@example.test", role: "support", permissions: ["today.view", "system.view", "jobs.view", "users.support", "privacy.manage"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: false } };
it("nav lists sixteen modules in order", () => {
  expect(ADMIN_NAV.map(n => n.label)).toEqual(["Today", "Jobs & schedules", "Stored results", "Data pipelines", "Imports & data quality", "Source checks", "Rules & settings", "Reference data", "Feature flags", "Users & support", "Privacy requests", "Email & messages", "MF Central", "System", "Content", "Admins & audit"]);
  expect(ADMIN_NAV.map(n => n.route)).toEqual(["/admin", "/admin/jobs", "/admin/results", "/admin/pipelines", "/admin/imports", "/admin/sources", "/admin/settings", "/admin/reference", "/admin/flags", "/admin/users", "/admin/privacy", "/admin/email", "/admin/mf-central", "/admin/system", "/admin/content", "/admin/audit"]);
});
it("support does not see Rules & settings", () => expect(visibleNav(staff).map(n => n.id)).not.toContain("settings"));
it("Reviewer sees only Rules & settings and Reference data", () => expect(visibleNav({ ...staff, role: "reviewer", permissions: ["taxrules.approve", "refdata.taxclass"] }).map(n => n.id)).toEqual(["settings", "reference"]));
it("MF Central hidden until the flag is on", () => {
  const granted = { ...staff, permissions: ADMIN_NAV.map(n => n.permission) };
  expect(visibleNav(granted).map(n => n.id)).not.toContain("mf-central");
  expect(visibleNav({ ...granted, features: { mfcentral: true } }).map(n => n.id)).toContain("mf-central");
});
