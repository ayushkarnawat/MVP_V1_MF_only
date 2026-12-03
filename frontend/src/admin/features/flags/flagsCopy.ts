export const flagsCopy = {
  title: "Feature flags", subtitle: "Switch features on or off per environment without a deploy. A switch on production needs an Owner.",
  headers: ["Feature", "Local", "Staging", "Production", "Last change"],
  productionNote: "Turning a flag on in Production asks for a reason and a second Owner's confirmation code. The flag change is written to the audit log.",
  // NEW: flag confirmation dialog is not drawn (C7).
  NEW_reason: "Reason", NEW_secondOwnerCode: "Second Owner's confirmation code", NEW_confirm: "Confirm", NEW_cancel: "Cancel", NEW_saved: "Flag change recorded.", NEW_error: "Could not record this flag change. Try again.",
} as const;
