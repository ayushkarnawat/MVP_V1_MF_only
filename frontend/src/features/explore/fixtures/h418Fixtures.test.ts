import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it } from "vitest";
import { growthSchema, returnsSchema } from "../types";
const ROOT = process.cwd();
const read = (name: string) => JSON.parse(readFileSync(resolve(ROOT, `src/features/explore/fixtures/${name}.json`), "utf8"));
for (const [name, schema] of Object.entries({ growth: growthSchema, returns: returnsSchema })) {
  it(`${name} satisfies its strict schema`, () => { expect(schema.check(read(name), "$")).toEqual([]); });
  const backend = resolve(ROOT, `../backend/tests/golden/explore/${name}.json`);
  it.skipIf(!existsSync(backend))(`${name} is a byte copy of the backend golden`, () => {
    expect(readFileSync(resolve(ROOT, `src/features/explore/fixtures/${name}.json`))).toEqual(readFileSync(backend));
  });
  it(`${name} rejects extra fields, invalid status, reason and numeric decimals`, () => {
    for (const patch of [{ extra: true }, { status: "other" }]) expect(schema.check({ ...read(name), ...patch }, "$").length).toBeGreaterThan(0);
    expect(schema.check({ status: "unavailable", reason: "other" }, "$").length).toBeGreaterThan(0);
    const value = read(name);
    if (name === "growth") value.points[0].fund = 10000; else value.periods[0].fund_pct = 1;
    expect(schema.check(value, "$").length).toBeGreaterThan(0);
  });
  it(`${name} accepts both unavailable reasons`, () => {
    for (const reason of ["no_prices", "price_data_invalid"]) expect(schema.check({ status: "unavailable", reason }, "$")).toEqual([]);
  });
  it(`${name} rejects unknown nested fields, bad periods, dates and ids`, () => {
    const value = read(name);
    const item = name === "growth" ? value.points[0] : value.periods[0]; item.extra = true;
    expect(schema.check(value, "$").length).toBeGreaterThan(0);
    for (const patch of [{ scheme_id: "x" }, { end_date: "bad" }, { benchmark: { status: "ready", key: "x", label: "X", extra: true } }]) expect(schema.check({ ...read(name), ...patch }, "$").length).toBeGreaterThan(0);
    const badPeriod = read(name);
    if (name === "growth") badPeriod.period = "2Y"; else badPeriod.periods[0].key = "3M";
    expect(schema.check(badPeriod, "$").length).toBeGreaterThan(0);
  });
}
