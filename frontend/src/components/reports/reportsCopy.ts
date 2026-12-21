// RX 4–9; owner-approved additions are specified in Task 10 and the handoff.
export const REPORTS_COPY = {
  taxTitle: "Create a Capital Gains & Tax Report",
  taxIntro: "A formal report for your records or your CA. It is saved to Vault › Reports and downloaded.",
  taxYear: "Tax year", year: "FY {year} (Apr {start} – Mar {end})", for: "For", family: "Family",
  familyHint: "Family: one report, one part per member (tax is per PAN)", sections: "SECTIONS",
  folios: "Show folio numbers", unknownApart: "List lots with unknown purchase dates separately", unknownHint: "Kept out of the totals",
  rules: "Rules {version}. Estimates only, not tax advice.", rulesChanged: "Rules {version} · changed after the CA's review", create: "Create report", cancel: "Cancel",
  creating: "Creating your report…",
  runInBackground: "Run in background",
  bgPreparing: "Preparing your report... {percent}%",
  bgReady: "Your report is ready.",
  bgOpen: "Open",
  working: "Working out each member's lots under the FY {year} rules ({version}).",
  part: "{name}'s part ({index} of {total})…", partDone: "{name}'s part done", aboutTime: "About {seconds} seconds",
  keepUsing: "You can keep using Unifolio. The report goes to Vault › Reports when it's ready.",
  saved: "Report saved to your Vault", downloaded: "Downloaded to your device. A copy is in",
  vaultReports: "Vault › Reports", savedEnd: ", where you can download it again or delete it.",
  downloadAgain: "Download again", openVault: "Open in Vault", done: "Done",
  vaultFull: "Downloaded. Your Vault is full, so no copy was kept.", freeUpSpace: "Free up space",
  failed: "We couldn't make this report. Try again.", tryAgain: "Try again",
  download: "Download", rename: "Rename", delete: "Delete", createAgain: "Create again with today's data",
  journalTitle: "Export notes", journalIntro: "A PDF of your notes, saved to Vault › Reports and downloaded.",
  whichNotes: "WHICH NOTES", currentView: "The {n} notes in your current view", selectedNotes: "The {n} notes you selected", allNotes: "All {n} notes",
  viewFilter: "Type: {type} · Tag: #{tag}", narrow: "NARROW IT", tags: "Tags", type: "Type", dates: "Dates", funds: "Funds", all: "All",
  dateRange: "{from} – today", fundNote: "Fund note", advisor: "Advisor / CA", custom: "Custom",
  layout: "LAYOUT", chapter: "In date order, as a chapter", tagIndex: "Tag index page", tagIndexHint: "Each tag and the notes that carry it",
  snapshots: "Fund snapshots inside notes", snapshotsHint: "As captured when each note was written", versions: "Earlier versions of edited notes",
  journalSize: "{notes} notes · about {pages} pages", createPdf: "Create PDF",
  whatIfTitle: "Save this result as a report", whatIfSubtitle: "{from} → {to} · {member} · {years} years",
  name: "Name", whatIfName: "What-If: {from} → {to}, {month}", contents: "WHAT IT CONTAINS",
  inputs: "Your inputs and assumptions", inputsHint: "Funds, amounts, the returns you typed, horizon", costs: "Cost and tax lines, each with its rule",
  result: "Keep vs switch result and break-even ({percent}%)", sensitivity: "Sensitivity grid", byYear: "Difference if sold in each year",
  calculatorNote: '"A calculator, not a recommendation" note', alwaysIncluded: "Always included",
  journalSeparate: '"Save to Journal" is separate: it makes a note where you write your own view. This saves the numbers as a PDF in Vault › Reports.',
  saveReport: "Save report",
} as const;

export const REPORT_SECTIONS = [
  { id: "summary", title: "Summary", note: "The four tiles and how the estimate is worked out" },
  { id: "realised", title: "Realised gains by fund house and fund", note: "" },
  { id: "unrealised", title: "Unrealised gains", note: "Long-term and short-term, by fund" },
  { id: "idcw", title: "IDCW (dividend) income received", note: "Taxed as income, listed per fund" },
  { id: "schedule", title: "Lot-wise schedule for your CA", note: "Every lot sold, in the order of the ITR capital-gains schedule" },
  { id: "rules", title: "Rule table version and disclaimer", note: "Always included", required: true },
] as const;

export const REPORT_KIND_CARDS = [
  { kind: "tax", title: "Capital Gains & Tax Report", detail: "Made from Tax & Gains › Create report" },
  { kind: "journal", title: "Journal notes", detail: "Made from Journal › Export notes" },
  { kind: "what_if", title: "What-If result", detail: "Made from What-If › Save as report" },
] as const;

export const REPORTS_VAULT_PATH = "/portfolio/mutual-funds/vault?view=created";
