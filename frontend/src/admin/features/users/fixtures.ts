import type { AdminMe } from "../../lib/adminTypes";
import type { BreakglassState, UsersAccount } from "./usersApi";
export const accountMockup: UsersAccount = {
  account_id: "00000000-0000-4000-8000-000000007f3c", email_masked: "r••••.s•••••@example.test", phone_id: "+91 ••••• ••210 · ID 7f3c…a91e", initials: "RS", status: "Active", query: "rahul.s",
  facts: [["Signed up", "14 Sep 2026"], ["Family members", "3 (Head of Family: self)"], ["Last import", "02 Nov 2026 · CAS · confirmed"], ["Last sign-in", "29 Nov 2026, 21:04"], ["Vault", "14 documents · 22 MB"], ["Consent records", "4 · latest v3 (12 Oct)"]],
  problems: [["02 Nov", "Asha", "Locked PDF: wrong password twice, then fine"], ["18 Oct", "Rahul", "PAN belongs to another account (popup shown)"]],
  members: [{ name: "Rahul", route: "MF Central" }, { name: "Asha", route: "CAS" }, { name: "Priya", route: "CAS and MF Central" }],
};
export const breakglassDialog: BreakglassState = { ticket: "SUP-1184", reason: "User reports Overview total differs from CAS by ₹1,200 after the 02 Nov import; need to compare folio closing units.", minutes: 30, request_id: null, waiting_owner: false };
export const breakglassWaitingOwner: BreakglassState = { ...breakglassDialog, request_id: "request-1", waiting_owner: true };
export const usersOwner: AdminMe = { id: "admin-alpha", name: "Alpha", email: "alpha@example.test", role: "owner", permissions: ["users.support", "users.breakglass"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
export const usersSupport: AdminMe = { ...usersOwner, role: "support" };
