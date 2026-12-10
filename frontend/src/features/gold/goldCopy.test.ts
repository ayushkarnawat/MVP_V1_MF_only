import { expect, it } from "vitest";
import { goldCopy } from "./goldCopy";

it("keeps the approved gold rate explanation and three-step flow", () => {
  expect(goldCopy.rateExplanation).toBe("Unifolio's estimate of the 24K (999) gold price, before GST and making charges. Usually within 0.5% of the market benchmark. Jewellers' buy and sell prices differ.");
  expect(goldCopy.steps).toEqual(["Type", "Details", "Review"]);
  expect(JSON.stringify(goldCopy)).not.toMatch(/IBJA|—/);
});
