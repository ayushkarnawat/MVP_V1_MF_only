import type { EditorDoc, JournalFixture, JournalNote, JournalType, NoteListItem, NoteVersion, ImportJournalSummary } from "./types";
const paragraph = (text: string) => ({ type: "paragraph", content: [{ type: "text", text }] });
const holding = "The fund manager who ran it since 2016 moved on. The new manager comes from the same house and the mandate is unchanged, so I'm not exiting on the news alone (see Lesson: don't sell on news).";
const checks = ["Check the October portfolio for style drift", "Two quarters of under-performance against the category", "A change in the fund's mandate or benchmark"];
// Synthetic continuation completes the plan's 148-word fixture; the drawn text above is verbatim.
const continuation = "I will compare the next portfolio with the mandate and write down any meaningful change before deciding. The review date is a reminder to inspect the evidence, rather than a deadline to sell. I also want to distinguish a change in the investment process from ordinary short term performance. The original reason for holding remains the reference point. A later note will record what I learned from this decision. Will review after 6 months instead of exiting now. Record the evidence.";
const alphaText = ["Why I'm holding", holding, "What would change my mind", ...checks, continuation].join("\n");
const alphaDoc: EditorDoc = { type: "doc", content: [
  { type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: "Why I'm holding" }] },
  paragraph(holding),
  { type: "fundBlock", attrs: { scheme_id: "alpha", captured_on: "2026-07-02", nav: "512.40", value: "943800", units: "1842.315", nav_change_pct: "19.1" } },
  { type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: "What would change my mind" }] },
  { type: "taskList", content: checks.map(text => ({ type: "taskItem", attrs: { checked: false }, content: [paragraph(text)] })) },
  paragraph(continuation),
] };
export const ALPHA_NOTE: JournalNote = {
  id: "alpha-note", type_key: "fund_note", custom_type_id: null, title: "Alpha Flexi Cap: manager change",
  excerpt: "Will review after 6 months instead of exiting now. What would change my mind…", note_date: "2026-07-02",
  tags: ["review"], chips: ["Alpha Flexi Cap"], has_review: true, pinned: true,
  body_json: alphaDoc, body_text: alphaText, review_on: "2027-01-02", word_count: 148, version: 3,
  links: [{ kind: "scheme", target_id: "alpha", label: "Fund: Alpha Flexi Cap" }, { kind: "member", target_id: "rahul", label: "Rahul" }, { kind: "contact", target_id: "rakesh", label: "Contact: Rakesh Mehta (ARN)" }],
  snapshots: { captured_on: "2026-07-02", nav: "512.40", value: "943800", units: "1842.315", nav_change_pct: "19.1", category_change_pct: "16.4" },
  created_at: "2026-07-02T21:30:00+05:30", updated_at: "2026-11-30T10:42:00+05:30", deleted_at: null,
};
export const JOURNAL_TYPES: JournalType[] = [
  { key: "fund_note", id: null, label: "Fund note", token: "--c3", colour: null, count: 6, headings: ["Why I'm holding", "What would change my mind"], archived_at: null },
  { key: "goal", id: null, label: "Goal", token: "--c1", colour: null, count: 3, headings: [], archived_at: null },
  { key: "life_event", id: null, label: "Life event", token: "--c7", colour: null, count: 2, headings: [], archived_at: null },
  { key: "market_view", id: null, label: "Market view", token: "--c6", colour: null, count: 2, headings: [], archived_at: null },
  { key: "advisor_ca", id: null, label: "Advisor / CA", token: "--c4", colour: null, count: 2, headings: ["What we discussed", "What we decided", "Action items"], archived_at: null },
  { key: "idea_watchlist", id: null, label: "Idea / watchlist", token: "--c2", colour: null, count: 1, headings: [], archived_at: null },
  { key: "lesson", id: null, label: "Lesson learnt", token: "--c5", colour: null, count: 1, headings: [], archived_at: null },
  { key: "free_note", id: null, label: "Free note", token: "--ui-text-muted", colour: null, count: 0, headings: [], archived_at: null },
  { key: "custom", id: "tax-planning", label: "Tax planning", token: "--c3", colour: "violet", count: 2, headings: [], archived_at: null },
  { key: "custom", id: "sip-changes", label: "SIP changes", token: "--c1", colour: "sky", count: 1, headings: [], archived_at: null },
];
const note = (id: string, type_key: NoteListItem["type_key"], title: string, values: Partial<NoteListItem> = {}): NoteListItem => ({
  id, type_key, custom_type_id: null, title, excerpt: "", note_date: "2026-06-01", tags: [], chips: [], links: [], has_review: false, pinned: false, ...values,
});
// The mockup specifies 18 notes but its type counters total 20. Preserve both reference values for review.
export const WORKSPACE: JournalFixture = {
  today: "2026-11-30T10:42:00+05:30", selected: ALPHA_NOTE, types: JOURNAL_TYPES,
  tags: ["tax", "review", "sip", "emergency", "education"], counts: { all: 18, pinned: 3, review_due: 2 },
  notes: [
    note(ALPHA_NOTE.id, "fund_note", ALPHA_NOTE.title, { excerpt: ALPHA_NOTE.excerpt, note_date: "2026-07-02", chips: ["Alpha Flexi Cap"], has_review: true, pinned: true }),
    note("tax-note", "custom", "Harvest ₹1.25 L LTCG before March", { custom_type_id: "tax-planning", note_date: "2026-11-18", excerpt: "Sell and rebuy enough Beacon Large Cap units to use this year's exemption…", chips: ["Rahul"], tags: ["tax"], has_review: true, pinned: true }),
    note("job-note", "life_event", "Priya's job change", { note_date: "2026-11-05", excerpt: "Income uneven for about 6 months. Keep 6 months' expenses in liquid funds…", chips: ["Priya"] }),
    note("ca-note", "advisor_ca", "Annual review with CA", { note_date: "2026-10-28", excerpt: "Discussed debt fund taxation. Decided to wait till April before moving…", chips: ["Anita Kulkarni"], tags: ["tax"] }),
    note("college-note", "goal", "Arjun's college fund · 2034", { note_date: "2026-09-14", excerpt: "Target ₹40 L in today's money. Equity till 2031, then move gradually…", chips: ["Children's education"], tags: ["education"], pinned: true }),
    note("beacon-note", "fund_note", "Beacon Large Cap: annual check"),
    note("crest-note", "fund_note", "Crest Mid Cap: SIP decision", { tags: ["sip"] }),
    note("liquid-note", "fund_note", "Beacon Liquid: reserve", { tags: ["emergency"] }),
    note("home-goal", "goal", "Home deposit"), note("travel-goal", "goal", "Family travel"),
    note("retirement-event", "life_event", "Asha's retirement"),
    note("market-note", "market_view", "Market review in June"), note("market-note-two", "market_view", "What changed this quarter"),
    note("advisor-note", "advisor_ca", "Meeting with Rakesh"),
    note("idea-note", "idea_watchlist", "Questions for the next review"),
    note("lesson-note", "lesson", "Lesson: don't sell on news"),
    note("tax-note-two", "custom", "Tax documents to collect", { custom_type_id: "tax-planning" }),
    note("sip-note", "custom", "SIP change record", { custom_type_id: "sip-changes", tags: ["sip"] }),
  ],
};
export const TYPE_MENU = { types: JOURNAL_TYPES, selected: "fund_note" as const };
export const CUSTOM_TYPE = { name: "Insurance review", colour: "pink" as const, headings: ["Policy and insurer", "Premium and renewal date", "What I decided"] };
export const REVIEW_DUE: JournalFixture = { ...WORKSPACE, today: "2027-01-02T10:42:00+05:30", notes: WORKSPACE.notes.slice(0, 2) };
const oldDoc = JSON.parse(JSON.stringify(alphaDoc).replace("after 6 months", "after 3 months")) as EditorDoc;
export const VERSION_HISTORY: { note: JournalNote; versions: NoteVersion[] } = {
  note: ALPHA_NOTE, versions: [
    { note_id: ALPHA_NOTE.id, version: 3, title: ALPHA_NOTE.title, body_json: alphaDoc, saved_at: ALPHA_NOTE.updated_at, label: "Current version" },
    { note_id: ALPHA_NOTE.id, version: 2, title: ALPHA_NOTE.title, body_json: oldDoc, saved_at: "2026-10-28T19:05:00+05:30", label: 'Added "What would change my mind"' },
    { note_id: ALPHA_NOTE.id, version: 1, title: ALPHA_NOTE.title, body_json: { type: "doc", content: [paragraph(holding)] }, saved_at: ALPHA_NOTE.created_at, label: "Created" },
  ],
};
export const SEARCH: JournalFixture & { query: string } = { ...WORKSPACE, query: "tax", notes: [WORKSPACE.notes[1], WORKSPACE.notes[3]] };
export const FIRST_VISIT: JournalFixture = { ...WORKSPACE, notes: [], selected: null, counts: { all: 0, pinned: 0, review_due: 0 }, types: JOURNAL_TYPES.map(type => ({ ...type, count: 0 })), tags: [] };
export const IMPORT_LATER: ImportJournalSummary = { member_id: "rahul", first_import: false, count: 3, kinds: ["a new fund", "a stopped SIP", "a fund fully sold"] };
export const IMPORT_FIRST: ImportJournalSummary = { member_id: "asha", first_import: true, count: 0, kinds: [] };

export const WORTH_NOTING: import("./types").WorthNotingOut = { total: 6, items: [
  { event_id: "overlap-event", kind: "overlap_rising", label: "OVERLAP RISING", text: "Alpha Flexi Cap and Beacon Large Cap now share 52% of their holdings, up from 38% in July.", source_label: "From: Overlap tab", occurred_on: "2026-11-27" },
  { event_id: "manager-event", kind: "manager_changed", label: "FUND MANAGER CHANGED", text: "Crest Mid Cap has a new fund manager from 1 Nov 2026.", source_label: "From: Factsheet", occurred_on: "2026-11-01" },
  { event_id: "new-fund-event", kind: "new_fund", label: "NEW FUND", text: "Iota Balanced Advantage appeared in Rahul's 12 Nov statement.", source_label: "From: Import", occurred_on: "2026-11-12" },
  { event_id: "sip-event", kind: "sip_stopped", label: "SIP STOPPED", text: "Echo ELSS: no SIP instalment in October or November.", source_label: "From: Transactions", occurred_on: "2026-11-27" },
] };
export const DRAFT_OVERLAP: import("./types").NoteCreate = {
  member_id: "rahul", type_key: "fund_note", title: "Overlap rising: Alpha Flexi Cap and Beacon Large Cap",
  note_date: "2026-11-27", tags: ["overlap"], from_event_id: "overlap-event",
  links: [{ kind: "scheme", target_id: "alpha", label: "Fund: Alpha Flexi Cap" }, { kind: "scheme", target_id: "beacon", label: "Fund: Beacon Large Cap" }, { kind: "member", target_id: "rahul", label: "Rahul" }],
  body_doc: { type: "doc", content: [
    { type: "factsBlock", attrs: { source: "Fund disclosures, Jul–Nov 2026", months: ["Jul", "Aug", "Sep", "Oct", "Nov"], common_holdings: ["38%", "41%", "45%", "49%", "52%"], shared_stocks: ["HDFC Bank", "ICICI Bank", "Infosys", "Reliance Industries"] } },
    { type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: "My take" }] }, { type: "paragraph" },
    { type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: "What I'll do" }] }, { type: "paragraph" },
  ] },
};
export const INSERT_MENU = [
  { key: "fundBlock", label: "Fund snapshot", hint: "Value, NAV and units today" },
  { key: "mention", label: "Link a fund, member or contact", hint: "Type @" },
  { key: "taskList", label: "Checklist", hint: "Action items with tick boxes" },
  { key: "table", label: "Table", hint: "Rows and columns" },
  { key: "blockquote", label: "Quote", hint: "Something someone said" },
  { key: "date", label: "Date", hint: "Today or pick one" }, { key: "bulletList", label: "Bulleted list", hint: "" },
];
export const OVERLAP_ROW = {
  typeKey: "fund_note" as const, source: "overlap" as const,
  title: "Overlap rising: Alpha Flexi Cap and Beacon Large Cap",
  links: [{ kind: "scheme", targetId: "alpha", label: "Alpha Flexi Cap" }, { kind: "scheme", targetId: "beacon", label: "Beacon Large Cap" }],
  factsBlock: DRAFT_OVERLAP.body_doc.content![0],
};
export const MENTION_ITEMS: import("./types").MentionItem[] = [
  { kind: "scheme", target_id: "alpha", label: "Alpha Flexi Cap" },
  { kind: "member", target_id: "rahul", label: "Rahul" },
  { kind: "contact", target_id: "vikram", label: "Vikram Rao" },
];
export const TIMELINE_EVENTS: import("./types").TimelineEvent[] = [
  { id: "history-event", occurred_on: "2021-04-01", text: "Asha's statement imported", from_history: true },
  { id: "later-event", occurred_on: "2026-11-12", text: WORTH_NOTING.items[2].text, from_history: false },
];
export const CONTEXT = { fund_name: "Alpha Flexi Cap", units: "1842.315", value: "943800", xirr: "14.2", xray: [], notes: [{ id: ALPHA_NOTE.id, title: ALPHA_NOTE.title }] };
export const ATTACHMENT = { id: "document-1", name: "review.pdf", mime: "application/pdf", size_bytes: 1024 };
