import { expect, it } from "vitest";
import { compareSchema } from "../types";
import compare_two from "./compare_two.json";
import compare_one from "./compare_one.json";
import compare_overlap from "./compare_overlap.json";

it("compare_two satisfies the wire contract", () => { expect(compareSchema.check(compare_two, "compare_two")).toEqual([]); });
it("compare_one satisfies the wire contract", () => { expect(compareSchema.check(compare_one, "compare_one")).toEqual([]); });
it("compare_overlap satisfies the wire contract", () => { expect(compareSchema.check(compare_overlap, "compare_overlap")).toEqual([]); });
