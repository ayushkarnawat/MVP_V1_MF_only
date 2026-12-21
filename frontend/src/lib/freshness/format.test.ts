import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ageText, barDismissed, barModel, chipText, dismissBar, formatDayMonth, rowsInScope } from "./format";
import { fxAllCurrent, fxPriyaOutdated, fxTwoOutdated } from "./fixtures";

beforeEach(() => localStorage.clear());
afterEach(() => vi.restoreAllMocks());
describe("freshness formatting", () => {
  it("keeps_the_current_chip_unchanged", () => {
    expect(chipText(fxAllCurrent.rows, "Data from 3 of 3 family members"))
      .toEqual({ text: "Data from 3 of 3 family members", tone: "ok" });
  });
  it("names_one_outdated_member_and_warns_for_due_soon_alone", () => {
    expect(chipText(fxPriyaOutdated.rows, null)).toEqual({ text: "Priya's data is 37 days old", tone: "warn" });
    expect(chipText([fxPriyaOutdated.rows[2]], null)).toEqual({ text: "Asha's data is 30 days old", tone: "warn" });
    expect(chipText(fxTwoOutdated.rows, null)).toEqual({ text: "2 members' data is out of date", tone: "warn" });
  });
  it("uses_server_statuses_from_settings_instead_of_hard_coded_day_bands", () => {
    const response = { ...fxPriyaOutdated, amber_days: 40, red_days: 50,
      rows: fxPriyaOutdated.rows.map(row => ({ ...row, status: "up_to_date" as const })) };
    expect(chipText(response.rows, "Data from 3 of 3 family members").tone).toBe("ok");
    expect(barModel(response.rows)).toBeNull();
    const due = { ...fxPriyaOutdated.rows[1], days: 35, status: "due_soon" as const };
    expect(chipText([due], null).tone).toBe("warn");
    expect(barModel([due])).toBeNull();
    expect(barModel([{ ...due, days: 36, status: "outdated" }])?.names).toEqual(["Priya"]);
  });
  it("bar_names_only_outdated_members_and_is_absent_when_current", () => {
    expect(barModel(fxPriyaOutdated.rows)).toEqual({ names: ["Priya"], rows: [fxPriyaOutdated.rows[1]] });
    expect(barModel(fxAllCurrent.rows)).toBeNull();
  });
  it("formats_ages_and_dates", () => {
    expect(ageText(0)).toBe("today");
    expect(ageText(1)).toBe("1 day");
    expect(ageText(2)).toBe("2 days");
    expect(ageText(null)).toBe("No data yet");
    expect(formatDayMonth("2026-10-24")).toBe("24 Oct");
  });
  it("dismisses_for_seven_days_per_account", () => {
    const now = Date.parse("2026-11-30T10:00:00+05:30");
    expect(barDismissed("sharma", now)).toBe(false);
    dismissBar("sharma", now);
    expect(barDismissed("sharma", now)).toBe(true);
    expect(barDismissed("other", now)).toBe(false);
    expect(barDismissed("sharma", now + 7 * 86400000 - 1)).toBe(true);
    expect(barDismissed("sharma", now + 7 * 86400000 + 1)).toBe(false);
  });
  it("unavailable_storage_does_not_throw_or_hide_the_bar", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("unavailable"); });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("unavailable"); });
    expect(barDismissed("sharma", 1000)).toBe(false);
    expect(() => dismissBar("sharma", 1000)).not.toThrow();
  });
  it("filters_member_scope_and_keeps_aggregate_scope", () => {
    expect(rowsInScope(fxPriyaOutdated.rows, { viewMode: "member", memberId: "priya" })).toEqual([fxPriyaOutdated.rows[1]]);
    expect(rowsInScope(fxPriyaOutdated.rows, { viewMode: "aggregate", memberId: null })).toEqual(fxPriyaOutdated.rows);
    expect(rowsInScope(fxPriyaOutdated.rows, { viewMode: "member", memberId: null })).toEqual([]);
  });
});
