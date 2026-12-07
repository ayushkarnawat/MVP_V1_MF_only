import { expect, it } from "vitest";
import { summarySchema } from "../types";
import held from "./summary_held.json";
import four from "./variants_four.json";
import directOnly from "./variants_direct_only.json";
import nullPlan from "./variants_null_plan.json";
import bonus from "./variants_bonus.json";

for (const [name, variants] of Object.entries({ four, directOnly, nullPlan, bonus })) {
  it(`${name} variants satisfy the summary wire contract`, () => {
    expect(summarySchema.check({ ...held, variants }, "summary")).toEqual([]);
  });
}

it("keeps four variants with exactly one held Regular plan", () => {
  expect(four).toHaveLength(4);
  expect(four.filter(variant => variant.held)).toHaveLength(1);
  expect(four.find(variant => variant.held)?.plan).toBe("regular");
});

it("keeps exactly one unknown plan", () => {
  expect(nullPlan.filter(variant => variant.plan === null)).toHaveLength(1);
});

it("keeps the Direct-only family without a Regular entry", () => {
  expect(directOnly.some(variant => variant.plan === "regular")).toBe(false);
});
