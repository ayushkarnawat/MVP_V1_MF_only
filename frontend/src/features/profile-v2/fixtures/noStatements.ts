import type { HouseholdMember } from "@/features/auth/types";

interface NoStatementsState {
  member: HouseholdMember;
  firstName: string;
  days: number;
  flagOn: boolean;
  now: string;
  snoozedAt: string | null;
}

// AM 2, 3, 5 and 9; every identity is invented.
export const noStatementsFresh: NoStatementsState = {
  member: {
    id: "m-asha", name: "Asha Sharma", relationship: "other", relationship_other_label: "Mother",
    origin: "manual", pan_masked: null, phone_number: null, email: null,
    name_from_statement: false, pan_conflict: null, pan_editable: true,
    profile_completion: 0, missing_fields: ["pan", "phone_number", "email"],
    removed_with_last_import: false, created_at: "2026-12-01T09:45:00+05:30", has_statements: false,
  },
  firstName: "Asha", days: 0, flagOn: false, now: "2026-12-01T10:00:00+05:30", snoozedAt: null,
};
export const noStatementsDay7: NoStatementsState = {
  ...noStatementsFresh, days: 7,
  member: { ...noStatementsFresh.member, created_at: "2026-11-24T09:45:00+05:30" },
};
export const flagOn: NoStatementsState = { ...noStatementsFresh, flagOn: true };
export const snoozed: NoStatementsState = { ...noStatementsFresh, snoozedAt: noStatementsFresh.now };
