import { expect, it } from "vitest";
import fixture from "./fixtures/home_allocation_gre.json";
import { netPropertyRow, trackedShare } from "./allocationMapping";
import type { AllocationPayload } from "./allocationMapping";

const allocation = fixture as AllocationPayload;
it.each<[string | null, string | null | undefined, string | null]>([
  ["500.00", "1000.00", "50.0"],
  ["-500.00", "1000.00", "-50.0"],
  ["-0.50", "1000.00", "-0.1"],
  ["0.00", "1000.00", "0.0"],
  ["1", "3", "33.3"],
  ["9007199254740993.01", "90071992547409930.10", "10.0"],
  ["500.00", "0.00", null],
  ["500.00", "-1000.00", null],
  [null, "1000.00", null],
  ["500.00", undefined, null],
])("maps %s of %s to a display share", (value, total, expected) => {
  expect(trackedShare(value, total)).toBe(expected);
});
it("selects an already-net source, ignoring zero sources without adding money", () => {
  const row = netPropertyRow({ ...allocation, tracked_wealth: "1000.00",
    by_source: { real_estate: { manual: "-500.00", mutual_funds: "0.00" } } });
  expect(row).toMatchObject({ value: "-500.00", percentage: "-50.0" });
});
it("uses the API net class total when present, even with several sources", () => {
  const row = netPropertyRow({ ...allocation, tracked_wealth: "1000.00", real_estate_net: "300.00",
    by_source: { real_estate: { manual: "100", mutual_funds: "200" } } });
  expect(row).toMatchObject({ value: "300.00", percentage: "30.0" });
});
it("keeps missing or multiple net sources unavailable", () => {
  expect(netPropertyRow({ ...allocation, by_source: undefined })).toBeNull();
  expect(netPropertyRow({ ...allocation, by_source: { real_estate: { manual: "100", mutual_funds: "200" } } })).toBeNull();
});
