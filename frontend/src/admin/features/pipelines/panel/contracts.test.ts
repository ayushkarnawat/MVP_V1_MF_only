import { describe, expect, it } from "vitest";
import * as fixtures from "./fixtures";
import type { CheckResult, CollectorDevice, DueItem, DueList, Intake, IntakeFile } from "./types";

// Each list must name every key of its type (the compiler checks that) and equal the server's keys (the test does).
const keys = <T,>(all: Record<keyof T, true>) => Object.keys(all).sort();
const DUE_LIST = keys<DueList>({ period: true, environment: true, auto_save: true, total: true, done: true, needs_look: true, to_do: true, items: true });
const DUE_ITEM = keys<DueItem>({ kind: true, amc_name: true, short_name: true, by_hand: true, status: true, problem_count: true, newest_period: true,
  last_month_files: true, page_url: true, allowed_hosts: true, hint: true, held_by_users: true, failure: true, intake_id: true, saved_at: true });
const FILE = keys<IntakeFile>({ name: true, sha256: true, size: true, page_url: true, received_at: true, device_id: true, label: true,
  date_found: true, date_from: true, result: true, reason: true, other_house: true });
const RESULT = keys<CheckResult>({ checked_at: true, matched: true, last_month_matched: true, date_found: true, date_from: true,
  weight_failures: true, sheets: true, unmatched: true, can_auto_save: true, blockers: true });
const INTAKE = keys<Intake>({ id: true, kind: true, amc_name: true, short_name: true, period: true, source: true, status: true, waiting: true,
  error: true, files: true, expected_labels: true, missing_labels: true, result: true, created_by_name: true, created_at: true, saved_at: true,
  saved_by_name: true, saved_count: true, removed_at: true, removed_reason: true });
const DEVICE = keys<CollectorDevice>({ id: true, name: true, connected_at: true, last_used_at: true, files_this_month: true, expires_at: true, revoked_at: true });
const of = (value: object) => Object.keys(value).sort();

describe("AMC pipeline contracts", () => {
  it("due lists have the frozen keys", () => {
    for (const due of [fixtures.dueList, fixtures.dueListAdmin, fixtures.dueListEmpty]) {
      expect(of(due)).toEqual(DUE_LIST);
      for (const item of due.items) expect(of(item)).toEqual(DUE_ITEM);
    }
  });

  it("intakes, their files and results have the frozen keys", () => {
    const all = [fixtures.intakeReady, fixtures.intakeCollecting, fixtures.intakeProblems, fixtures.intakeNeedsLook, fixtures.intakeError, ...fixtures.history];
    for (const intake of all) {
      expect(of(intake)).toEqual(INTAKE);
      for (const file of intake.files) expect(of(file)).toEqual(FILE);
      if (intake.result) expect(of(intake.result)).toEqual(RESULT);
    }
  });

  it("collectors have the frozen keys", () => {
    for (const device of fixtures.collectors) expect(of(device)).toEqual(DEVICE);
  });
});
