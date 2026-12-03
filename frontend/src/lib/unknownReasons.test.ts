import { expect, it } from "vitest";
import sentences from "./__fixtures__/unknownReasonSentences.json";
import { UNKNOWN_REASON_ACTIONS, unknownReasonSentence } from "./unknownReasons";
import type { UnknownReason } from "./unknownReasons";

const reasons: UnknownReason[] = [
  "not_in_source", "only_yes_no", "blank_in_statement", "summary_statement",
  "folio_not_seen", "stale", "history_incomplete",
];
const ctx = { fact_label: "units available", date: "1 Dec 2026", source: "CAS", month_year: "January 2024" };

it("mirrors exactly the seven backend sentence codes", () => {
  expect(Object.keys(sentences).sort()).toEqual([...reasons].sort());
});

it.each(reasons)("%s equals the backend fixture after placeholder substitution", reason => {
  const expected = Object.entries(ctx).reduce((sentence, [key, value]) => sentence.replaceAll(`{${key}}`, value), sentences[reason]);
  expect(unknownReasonSentence(reason, ctx)).toBe(expected);
  expect(expected).not.toMatch(/\{\w+\}/);
});

it("replaces the date in blank and stale reasons from ctx", () => {
  expect(unknownReasonSentence("blank_in_statement", { date: "1 Dec 2026" })).toBe("Your CAS of 1 Dec 2026 left this blank for this folio.");
  expect(unknownReasonSentence("stale", { date: "1 Dec 2026", source: "MF Central" })).toBe("Last seen 1 Dec 2026 in your MF Central. It may have changed.");
});

it("uses the flag-off sentence only for not_in_source", () => {
  expect(unknownReasonSentence("not_in_source", { ...ctx, flag: "off" })).toBe("Only MF Central shows this. Coming soon.");
  expect(unknownReasonSentence("not_in_source", { ...ctx, flag: "on" })).toBe("Your CAS doesn't show units available. MF Central does.");
  expect(unknownReasonSentence("only_yes_no", { flag: "off" })).toBe("MF Central shows a nominee is registered but not their name.");
});

it("accepts omitted ctx for sentences without placeholders", () => {
  expect(unknownReasonSentence("summary_statement")).toBe("A summary CAS lists holdings only, no transactions or nominees.");
  expect(unknownReasonSentence("folio_not_seen")).toBe("This folio wasn't in your MF Central fetch, so we only have what your CAS showed.");
});

it("keeps the exact action labels and the unavailable-folio null action", () => {
  expect(UNKNOWN_REASON_ACTIONS).toEqual({
    not_in_source: { label: "Fetch from MF Central", flagOffLabel: "Only MF Central shows this. Coming soon." },
    only_yes_no: { label: "Add a detailed CAS to see names" },
    blank_in_statement: { label: "Ask CAMS" },
    summary_statement: { label: "Upload a detailed CAS" },
    folio_not_seen: null,
    stale: { label: "Update" },
    history_incomplete: { label: "Upload a full-history CAS" },
  });
});

it("contains no pp unit, N/A or em dash", () => {
  const copy = [
    ...reasons.map(reason => unknownReasonSentence(reason, ctx)),
    unknownReasonSentence("not_in_source", { flag: "off" }),
    ...Object.values(UNKNOWN_REASON_ACTIONS).flatMap(action => action ? [action.label, action.flagOffLabel ?? ""] : []),
  ];
  for (const sentence of copy) expect(sentence).not.toMatch(/\bpp\b|N\/A|\u2014/);
});
