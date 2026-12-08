import { expect, it } from "vitest";
import { glanceSchema, overviewSchema } from "../types";
import ready from "./overview_glance_ready.json";
import report from "./overview_report_ready.json";

it("checks both ready overview fixtures against the strict schema", () => {
  for (const fixture of [ready, report]) expect(overviewSchema.check(fixture, "$")).toEqual([]);
  expect(ready.glance.category_rank.status).toBe("ready");
  expect(ready.glance.benchmark.status).toBe("ready");
});

it("rejects malformed glance counts, decimal strings, dates, words and extra fields", () => {
  for (const patch of [
    { category_rank: { status: "ready", rank: -1, peers: 44, basis: "ret_3y" } },
    { category_rank: { status: "ready", rank: 1, peers: 1.5, basis: "ret_3y" } },
    { min_sip: 100 }, { min_lumpsum: "NaN" }, { riskometer_as_of: "2026-02-30" },
    { riskometer: "unknown" }, { extra: true },
    { benchmark: { ...ready.glance.benchmark, difference_pts: 3.1 } },
  ]) expect(glanceSchema.check({ ...ready.glance, ...patch }, "$")).not.toEqual([]);
});
