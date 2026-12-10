import { expect, it } from "vitest";
import { realEstateCopy } from "./realEstateCopy";

it("keeps the reference-only warning and property flow copy", () => {
  expect(realEstateCopy.referenceExplanation).toBe("Reference rate for stamp duty, not market value");
  expect(realEstateCopy.steps).toEqual(["Basics", "Cost and value", "Income and loan"]);
  expect(realEstateCopy.todoCopy.keepFixed).toBe("Keep my value fixed");
});
