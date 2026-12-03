export const privacyCopy = {
  title: "Privacy requests", subtitle: "Requests under the DPDP Act: access, correction, erasure, consent withdrawal and grievances, each with its due date.",
  log: "Log a request", headers: ["Received", "Account", "Kind", "Due", "Status"], downloadExport: "Download export", open: "Open", record: "Record",
  footer: "The data export is built from the same lists as the account-deletion cascade, so nothing the account holds is left out. Every step is in the audit log.",
  // NEW: request, erasure and audited-export dialogs are undrawn.
  NEW_reason: "Reason", NEW_account: "Account ID", NEW_kind: "Kind", NEW_detail: "Detail", NEW_received: "Received at",
  NEW_save: "Save request", NEW_confirmLabel: "Type the account label", NEW_erase: "Start erasure", NEW_cancel: "Cancel",
  NEW_close: "Close request", NEW_export: "Build export", NEW_exportTitle: "Download account data",
  NEW_approveDownload: "Approve download",
  NEW_waitingOwnerApproval: "Waiting for an Owner's approval",
  NEW_selfApprovalBlocked: "You logged this request, so another Owner must approve it.",
} as const;
