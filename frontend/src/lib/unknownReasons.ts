export type UnknownReason =
  | "not_in_source"
  | "only_yes_no"
  | "blank_in_statement"
  | "summary_statement"
  | "folio_not_seen"
  | "stale"
  | "history_incomplete";

const SENTENCES: Record<UnknownReason, string> = {
  not_in_source: "Your CAS doesn't show {fact_label}. MF Central does.",
  only_yes_no: "MF Central shows a nominee is registered but not their name.",
  blank_in_statement: "Your CAS of {date} left this blank for this folio.",
  summary_statement: "A summary CAS lists holdings only, no transactions or nominees.",
  folio_not_seen: "This folio wasn't in your MF Central fetch, so we only have what your CAS showed.",
  stale: "Last seen {date} in your {source}. It may have changed.",
  history_incomplete: "Your statement starts in {month_year}, so we don't know when units held before then were bought.",
};

const FLAG_OFF_SENTENCE = "Only MF Central shows this. Coming soon.";

export const UNKNOWN_REASON_ACTIONS: Record<UnknownReason, { label: string; flagOffLabel?: string } | null> = {
  not_in_source: { label: "Fetch from MF Central", flagOffLabel: FLAG_OFF_SENTENCE },
  only_yes_no: { label: "Add a detailed CAS to see names" },
  blank_in_statement: { label: "Ask CAMS" },
  summary_statement: { label: "Upload a detailed CAS" },
  folio_not_seen: null,
  stale: { label: "Update" },
  history_incomplete: { label: "Upload a full-history CAS" },
};

export function unknownReasonSentence(reason: UnknownReason, ctx: Record<string, string> = {}): string {
  if (reason === "not_in_source" && ctx.flag === "off") return FLAG_OFF_SENTENCE;
  return SENTENCES[reason].replace(/\{(\w+)\}/g, (placeholder: string, key: string) => ctx[key] ?? placeholder);
}
