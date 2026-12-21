export const qualityCopy = {
  title: "Imports & data quality",
  subtitle: "Things from imports a person should look at. Each shows both sides; nothing here blocks the rest of a user's import.",
  tileLabels: ["Source differences", "Held folios", "Units differ", "Stuck CAMS requests"],
  tileNotes: ["linked automatically (T4)", "waiting for a person (T5)", "after import (T9)", "older than 7 days"],
  headers: ["Account", "Folio", "What", "CAS says", "MF Central says", "Action"],
  resolve: "Resolve", open: "Open", seen: "Seen",
  // NEW: dialogs, empty and error states have no reference drawing (C7).
  NEW_empty: "Nothing needs a check.", NEW_resolveTitle: "Resolve this difference", NEW_reason: "Reason",
  NEW_add: "Add", NEW_link: "Link", NEW_discard: "Discard", NEW_cancel: "Cancel", NEW_save: "Save resolution",
  NEW_saved: "Difference resolved.", NEW_error: "Could not resolve this difference. Try again.",
} as const;
