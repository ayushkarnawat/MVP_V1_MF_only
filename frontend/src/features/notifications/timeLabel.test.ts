import { describe, expect, it } from "vitest";
import { formatNotificationTime } from "./timeLabel";

const now = new Date("2026-12-01T12:00:00+05:30");
describe("formatNotificationTime", () => {
  it.each([
    ["2026-12-01T10:00:00+05:30", "2 h ago"],
    ["2026-12-01T11:59:00+05:30", "1 h ago"],
    ["2026-11-30T23:59:00+05:30", "Yesterday"],
    ["2026-11-28T12:00:00+05:30", "28 Nov"],
    ["2025-11-28T12:00:00+05:30", "28 Nov 2025"],
    ["2026-12-01T13:00:00+05:30", "Just now"],
  ])("labels %s as %s in the Indian account timezone", (iso, expected) => {
    expect(formatNotificationTime(iso, now)).toBe(expected);
  });
  it("uses calendar yesterday even across a year boundary", () => {
    expect(formatNotificationTime("2025-12-31T23:55:00+05:30", new Date("2026-01-01T00:05:00+05:30"))).toBe("Yesterday");
  });
});
