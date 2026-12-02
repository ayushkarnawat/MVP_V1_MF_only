import type { AdminMe } from "../../lib/adminTypes";
import type { ContentData, ContentRow } from "./contentApi";
const vault: ContentRow = {
  id: "vault-storing-v1", kind: "consent", key: "vault_storing", version: 1, status: "draft", needs_legal_ok: true,
  effective_from: null, created_by: "admin-alpha", approved_by: null, published_at: null,
  body: { text: "We keep the statements and documents you add to your Vault, encrypted, until you delete them or close your account. We use them only to show them to you and to file them by fund and member. CAS files are never kept here: they follow the 30-day rule. You can download or delete any document at any time." },
  label: "Vault: storing documents", version_label: "v1 draft", effective_label: "Needs legal OK", accepted_label: "—",
};
export const contentConsents: ContentData = { rows: [
  { ...vault, id: "signup-v3", key: "signup", version: 3, label: "Sign-up and CAS import", version_label: "v3", effective_label: "12 Oct 2026", accepted_label: "1,903", status: "published", needs_legal_ok: false, body: {}, effective_from: "2026-10-12", published_at: "2026-10-12T09:12:00+05:30" },
  vault,
  { ...vault, id: "vault-forwarding-v1", key: "vault_forwarding", label: "Vault: forwarding address", body: {} },
  { ...vault, id: "mfcentral-fetch-v1", key: "mfcentral_fetch", label: "MF Central fetch", version_label: "v1", effective_label: "Hidden (flag off)", body: {} },
], selected: vault };
export const contentOwner: AdminMe = { id: "admin-alpha", name: "Alpha", email: "alpha@example.test", role: "owner", permissions: ["refdata.edit"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: false } };
