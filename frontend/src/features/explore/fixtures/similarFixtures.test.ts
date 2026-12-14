import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it } from "vitest";
import { similarFundsSchema } from "../types";

// vitest runs from the frontend folder; the jsdom environment has no file: import.meta.url.
const ROOT = process.cwd();
const read = () => JSON.parse(readFileSync(resolve(ROOT, "src/features/explore/fixtures/similar.json"), "utf8"));
const backend = resolve(ROOT, "../backend/tests/golden/explore/similar.json");

it("similar satisfies its wire contract", () => {
  expect(similarFundsSchema.check(read(), "similar")).toEqual([]);
});
// The frontend-only mirror has no backend goldens.
it.skipIf(!existsSync(backend))("similar is a byte-identical backend golden", () => {
  expect(readFileSync(resolve(ROOT, "src/features/explore/fixtures/similar.json"))).toEqual(readFileSync(backend));
});
it.each([{ extra: true }, { reason: "other" }, { scheme_id: "x" }, { as_of: "31-10-2026" }])(
  "similar rejects invalid envelope %j", patch => {
    expect(similarFundsSchema.check({ ...read(), ...patch }, "similar").length).toBeGreaterThan(0);
  },
);
it("similar requires held in each row", () => {
  const value = read(); delete value.rows[0].held;
  expect(similarFundsSchema.check(value, "similar").length).toBeGreaterThan(0);
});
it("similar rejects a string rank", () => {
  const value = read(); value.rows[0].rank = "1";
  expect(similarFundsSchema.check(value, "similar").length).toBeGreaterThan(0);
});
it.each([
  { rows: [], reason: "no_similar" },
  { rows: [], as_of: null, computed_at: null, reason: "metrics_not_ready" },
])("similar accepts empty response %j", patch => {
  expect(similarFundsSchema.check({ ...read(), ...patch }, "similar")).toEqual([]);
});
