import type { AddMemberRelationship } from "@/components/members/addMemberCopy";

export const members = [
  { id: "m-rahul", name: "Rahul Sharma", relationship: "self" },
  { id: "m-priya", name: "Priya Sharma", relationship: "spouse" },
  { id: "m-asha", name: "Asha Sharma", relationship: "parent" },
  { id: "m-arjun", name: "Arjun Sharma", relationship: "child" },
] as const;

interface AddMemberState {
  existingNames: readonly string[];
  name: string;
  relationship: AddMemberRelationship | null;
  otherLabel: string;
  mfCentralOn: boolean;
  createdMember: { id: string; name: string };
}

// A 2, A 3, A 4 (two validation regions), AM 1 (flag off/on).
export const emptyDialog: AddMemberState = {
  existingNames: members.slice(0, 3).map(member => member.name),
  name: "", relationship: null, otherLabel: "", mfCentralOn: false,
  createdMember: { id: "m-arjun", name: "Arjun Sharma" },
};
export const filledDialog: AddMemberState = {
  ...emptyDialog, name: "Arjun Sharma", relationship: "child",
};
export const duplicateWarning: AddMemberState = {
  ...emptyDialog, name: "Priya Sharma", relationship: "other",
  createdMember: { id: "m-priya-other", name: "Priya Sharma" },
};
export const otherNeedsLabel: AddMemberState = { ...duplicateWarning };
export const successFlagOff: AddMemberState = {
  ...emptyDialog, existingNames: members.slice(0, 2).map(member => member.name),
  name: "Asha Sharma", relationship: "parent",
  createdMember: { id: "m-asha", name: "Asha Sharma" },
};
export const successFlagOn: AddMemberState = { ...successFlagOff, mfCentralOn: true };
