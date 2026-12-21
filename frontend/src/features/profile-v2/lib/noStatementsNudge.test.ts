import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { isSnoozed, snooze, SNOOZE_DAYS } from "./noStatementsNudge";

const now = new Date("2026-12-01T10:00:00+05:30");
beforeEach(() => localStorage.clear());
afterEach(() => vi.restoreAllMocks());

describe("noStatementsNudge", () => {
  it("snooze_hides_for_exactly_three_days", () => {
    expect(SNOOZE_DAYS).toBe(3);
    expect(isSnoozed("asha", now)).toBe(false);
    snooze("asha", now);
    expect(isSnoozed("asha", new Date(now.getTime() + 3 * 86400000 - 1000))).toBe(true);
    expect(isSnoozed("asha", new Date(now.getTime() + 3 * 86400000))).toBe(false);
  });
  it("snooze_is_per_member", () => {
    snooze("asha", now);
    expect(isSnoozed("asha", now)).toBe(true);
    expect(isSnoozed("arjun", now)).toBe(false);
  });
  it("a_throwing_storage_means_not_snoozed_and_no_crash", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("unavailable"); });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("unavailable"); });
    expect(isSnoozed("asha", now)).toBe(false);
    expect(() => snooze("asha", now)).not.toThrow();
  });
});
