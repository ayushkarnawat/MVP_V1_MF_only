import type { AdminListRow, AdminMe } from "../../lib/adminTypes";
import type { InviteAdminBody } from "./adminsApi";

export const adminsList: AdminListRow[] = [
  { id: "admin-owner", name: "Ayush K.", email: "alpha@example.test", role: "owner", status: "active", last_sign_in_at: "2026-11-30T03:34:00Z", sessions: [
    { id: "session-owner", started: "2026-11-30T03:34:00Z", last_seen: "2026-11-30T03:42:00Z", ip_masked: "203.0.•.•" },
  ] },
  { id: "admin-ops", name: "N. R.", email: "ops@example.test", role: "ops", status: "active", last_sign_in_at: "2026-11-30T03:00:00Z", sessions: [
    { id: "session-ops", started: "2026-11-30T03:00:00Z", last_seen: "2026-11-30T03:40:00Z", ip_masked: "49.36.•.•" },
  ] },
  { id: "admin-support", name: "S. M.", email: "support@example.test", role: "support", status: "active", last_sign_in_at: "2026-11-29T05:45:00Z", sessions: [] },
  { id: "admin-reviewer", name: "Beacon R.", email: "beacon@example.test", role: "reviewer", status: "invited", last_sign_in_at: null, sessions: [] },
  { id: "admin-deactivated", name: "Crest P.", email: "crest@example.test", role: "ops", status: "deactivated", last_sign_in_at: "2026-11-10T02:30:00Z", sessions: [] },
];
export const adminsLastOwner: AdminListRow[] = adminsList.map(admin => ({ ...admin, sessions: admin.sessions.map(session => ({ ...session })), role: admin.id === "admin-deactivated" ? "owner" : admin.role }));
export const adminsOwner: AdminMe = {
  id: "admin-owner", name: "Ayush K.", email: "alpha@example.test", role: "owner",
  permissions: ["admins.manage", "audit.view"], environment: "staging",
  idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: false },
};
export const inviteDraft: InviteAdminBody = { name: "Delta P.", email: "delta@example.test", role: "reviewer", reason: "Monthly review access" };
