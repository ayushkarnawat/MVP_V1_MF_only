import { expect, it } from "vitest";
import { compareSchema } from "../types";
import golden from "./compare.json";
import compare_two from "./compare_two.json";
import compare_one from "./compare_one.json";
import compare_overlap from "./compare_overlap.json";

it("compare_two satisfies the wire contract", () => { expect(compareSchema.check(compare_two, "compare_two")).toEqual([]); });
it("compare_one satisfies the wire contract", () => { expect(compareSchema.check(compare_one, "compare_one")).toEqual([]); });
it("compare_overlap satisfies the wire contract", () => { expect(compareSchema.check(compare_overlap, "compare_overlap")).toEqual([]); });
it("the compare fixtures carry the two new fields on every row", () => {
  for (const fixture of [compare_two, compare_one, compare_overlap, golden]) {
    for (const row of fixture.rows) {
      for (const key of ["top10_weight", "manager_name", "manager_since"]) expect(Object.hasOwn(row, key)).toBe(true);
    }
  }
  expect(golden.rows[0].top10_weight).not.toBeNull();
  expect(golden.rows[0].manager_name).not.toBeNull();
  expect(golden.rows[0].manager_since).not.toBeNull();
  expect(golden.rows[1].manager_name).not.toBeNull(); expect(golden.rows[1].manager_since).toBeNull();
  expect(golden.rows[2].top10_weight).toBeNull(); expect(golden.rows[2].manager_name).toBeNull();
  expect(golden.rows[2].manager_since).toBeNull(); expect(golden.rows[2].holdings_as_of).toBeNull();
});
