import { expect, it } from "vitest";
import { overviewSchema, reportCardSchema, numbersWithContextSchema, whatChangedSchema, missingTagSchema } from "../types";
import overview from "./overview.json";
import ready from "./overview_report_ready.json";

it("checks the ready overview fixture against the strict X4-15 schema", () => {
  expect(overviewSchema.check(ready, "$")).toEqual([]);
  expect({ ...ready, report_card: overview.report_card, numbers_with_context: overview.numbers_with_context, what_changed: overview.what_changed }).toEqual(overview);
});
it("has all three research sections ready", () => {
  for (const key of ["report_card", "numbers_with_context", "what_changed"] as const) expect(ready[key].status).toBe("ready");
  expect(reportCardSchema.check(ready.report_card, "$.report_card")).toEqual([]);
  expect(numbersWithContextSchema.check(ready.numbers_with_context, "$.numbers_with_context")).toEqual([]);
  expect(whatChangedSchema.check(ready.what_changed, "$.what_changed")).toEqual([]);
});
it("covers each ready tag kind and checks the missing-tag variant", () => {
  const tags = ready.report_card.tags;
  expect(tags.map(tag => tag.key)).toEqual(["returns", "consistency", "risk", "cost", "fund_size", "manager"]);
  expect(tags.some(tag => tag.basis === "ret_3y")).toBe(true);
  expect(tags.some(tag => tag.key === "consistency" && tag.window_months === 36)).toBe(true);
  expect(tags.some(tag => tag.basis === "riskometer")).toBe(true);
  expect(tags.some(tag => tag.basis === "tenure")).toBe(true);
  const missing = { key: "returns", status: "unavailable", reason: "history_under_3_years" };
  expect(missingTagSchema.check(missing, "$")).toEqual([]);
  const variant = structuredClone(ready);
  expect(overviewSchema.check({ ...variant, report_card: { ...variant.report_card, tags: [missing, ...variant.report_card.tags.slice(1)] } }, "$")).toEqual([]);
});
