import { expect, it } from "vitest";
import { classesChanged, classOverrides } from "./debtFixtures";
import changedWire from "@/features/admin/fixtures/wire/classes_changed.json";
import overridesWire from "@/features/admin/fixtures/wire/class_overrides.json";

it.each([
  ["classes_changed", classesChanged, changedWire],
  ["class_overrides", classOverrides, overridesWire],
] as const)("test_fixture_keys_match_wire_sample: %s", (_name, fixture, wire) => {
  expect(fixture).toHaveLength(wire.length);
  expect(Object.keys(fixture[0]).sort()).toEqual(Object.keys(wire[0]).sort());
  expect(fixture).toEqual(wire);
});
