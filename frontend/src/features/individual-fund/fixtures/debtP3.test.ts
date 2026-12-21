import { describe, expect, it } from "vitest";
import * as fixtures from "./debtP3";
import corporatePerformance from "./wire/corporate_performance.json";
import liquidPerformance from "./wire/liquid_performance.json";
import giltPerformance from "./wire/gilt_performance.json";
import corporateRisk from "./wire/corporate_risk.json";
import liquidRisk from "./wire/liquid_risk.json";
import corporateComposition from "./wire/corporate_portfolio-composition.json";
import liquidComposition from "./wire/liquid_portfolio-composition.json";

describe("P3 wire fixtures", () => {
  it.each(Object.entries({ corporatePerformance, liquidPerformance, giltPerformance, corporateRisk, liquidRisk, corporateComposition, liquidComposition }))(
    "test_fixture_keys_match_wire_sample: %s", (name, wire) => {
      const fixture = fixtures[name as keyof typeof fixtures];
      expect(Object.keys(fixture).sort()).toEqual(Object.keys(wire).sort());
      // Deep equality also checks nested key sets, array entries, nulls and decimal strings.
      expect(fixture).toEqual(wire);
    },
  );
});
