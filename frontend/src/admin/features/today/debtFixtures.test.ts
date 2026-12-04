import { expect, it } from "vitest";
import { todayDebt } from "./debtFixtures";
import wire from "@/features/admin/fixtures/wire/today_debt.json";

it("test_fixture_keys_match_wire_sample: today_debt", () => {
  expect(Object.keys(todayDebt).sort()).toEqual(Object.keys(wire).sort());
  expect(todayDebt).toEqual(wire);
});
