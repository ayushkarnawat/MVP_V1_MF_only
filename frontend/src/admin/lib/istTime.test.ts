import { expect, it } from "vitest";
import { formatClock, formatStamp, formatTook, formatLongDate, relativeDay } from "./istTime";

it("formats the Today header in IST", () => expect(formatLongDate("2026-11-30T03:42:00Z")).toBe("Monday 30 Nov 2026, 09:12 IST"));
it("formats clocks and audit stamps", () => {
  expect(formatClock("2026-11-30T02:00:00Z")).toBe("07:30");
  expect(formatStamp("2026-11-30T03:34:00Z")).toBe("30 Nov 09:04");
});
it("formats job durations", () => {
  expect([252, 38, 660, null].map(formatTook)).toEqual(["4 m 12 s", "38 s", "11 m", "—"]);
});
it("relative day crosses midnight in IST and a year boundary", () => {
  const now = "2026-11-30T03:42:00Z";
  expect(relativeDay("2026-11-29T20:00:00Z", now)).toBe("Today");
  expect(relativeDay("2026-11-29T03:42:00Z", now)).toBe("Yesterday");
  expect(relativeDay("2026-12-01T03:42:00Z", now)).toBe("Tomorrow");
  expect(relativeDay("2026-11-10T03:42:00Z", now)).toBe("10 Nov");
  expect(relativeDay("2026-12-31T20:00:00Z", "2026-12-31T18:00:00Z")).toBe("Tomorrow");
});
