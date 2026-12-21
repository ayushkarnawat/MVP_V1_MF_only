import { describe, expect, it } from "vitest";
import { addedLabel, pronouns } from "./addedLabel";

describe("addedLabel", () => {
  const now = new Date("2026-12-01T10:00:00+05:30");
  it("under_one_hour_is_Added_just_now", () => {
    expect(addedLabel("2026-12-01T09:00:01+05:30", now)).toBe("Added just now");
  });
  it("same_IST_day_is_Added_today", () => {
    expect(addedLabel("2026-12-01T09:00:00+05:30", now)).toBe("Added today");
    expect(addedLabel("2026-11-30T18:30:00Z", now)).toBe("Added today");
  });
  it("previous_IST_day_is_Added_yesterday", () => {
    expect(addedLabel("2026-11-30T18:29:59Z", now)).toBe("Added yesterday");
  });
  it("two_or_more_days_is_Added_N_days_ago", () => {
    expect(addedLabel("2026-11-29T23:59:59+05:30", now)).toBe("Added 2 days ago");
    expect(addedLabel("2026-11-24T10:00:00+05:30", now)).toBe("Added 7 days ago");
  });
  it("null_input_gives_null", () => {
    expect(addedLabel(null, now)).toBeNull();
  });
  it("pronouns_are_neutral", () => {
    expect(pronouns()).toEqual({ subject: "they", possessive: "their" });
  });
});
