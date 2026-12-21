import { describe, expect, it } from "vitest";
import { flagEnabled } from "./featureFlags";

describe("flagEnabled", () => {
  it("false_when_me_is_null_or_flag_missing", () => {
    expect(flagEnabled(null, "mfcentral")).toBe(false);
    expect(flagEnabled({}, "mfcentral")).toBe(false);
    expect(flagEnabled({ flags: {} }, "mfcentral")).toBe(false);
    expect(flagEnabled({ flags: {} }, "toString")).toBe(false);
  });
  it("true_only_when_the_value_is_true", () => {
    expect(flagEnabled({ flags: { mfcentral: true } }, "mfcentral")).toBe(true);
    expect(flagEnabled({ flags: { mfcentral: false } }, "mfcentral")).toBe(false);
  });
});
