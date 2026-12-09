import { expect, it } from "vitest";
import { heldMockup } from "./fixtures";
import { scorerReviewCopy as copy } from "./scorerReviewCopy";

it("matches every SV6 page string exactly", () => {
  expect(copy.title).toBe("Scorer review");
  expect(copy.subtitle).toBe("Funds whose new score moved more than 15 points from the last published one. The old score keeps showing until you decide.");
  expect(copy.count(3)).toBe("3 scores waiting for your review");
  expect(copy.count(1)).toBe("1 score waiting for your review");
  expect(copy.asOf("2026-11-30")).toBe("as of 30 Nov 2026");
  expect(copy.headers).toEqual(["Fund", "Plan", "Last published", "New score", "Move", "Why held"]);
  expect(copy.keepOld).toBe("Keep old scores");
  expect(copy.publishSelected).toBe("Publish selected");
  expect(copy.publishTitle(3)).toBe("Publish 3 scores");
  expect(copy.publishTitle(1)).toBe("Publish 1 score");
  expect(copy.publishBody).toBe("The new scores replace the last published ones for everyone.");
  expect(copy.reason).toBe("Reason");
  expect(copy.cancel).toBe("Cancel");
  expect(copy.publish).toBe("Publish");
  expect(copy.empty).toBe("Nothing is waiting for your review.");
});

it("copies the three SV6 rows exactly", () => {
  expect(heldMockup.as_of).toBe("2026-11-30");
  expect(heldMockup.rows.map(({ fund_name, plan, old_score, old_band, new_score, new_band, move, why }) =>
    [fund_name, plan, old_band, old_score, new_band, new_score, move, why],
  )).toEqual([
    ["Summit Mid Cap Fund", "Regular", "Good", "77.0", "Average", "58.3", "−18.7", "Moved more than 15 points"],
    ["Crest Small Cap Fund", "Direct", "Good", "60.1", "Below Average", "41.9", "−18.2", "Moved more than 15 points"],
    ["Orbit ELSS Tax Saver", "Direct", "Average", "52.0", "Good", "69.0", "+17.0", "Moved more than 15 points"],
  ]);
});

it("handles an absent date and keeps draft copy explicit", () => {
  expect(copy.asOf(null)).toBe("");
  expect(copy.keepTitle(3)).toBe("Keep 3 old scores");
  expect(copy.keepTitle(1)).toBe("Keep 1 old score");
  expect(copy.keepBody).toBe("The last published scores keep showing for everyone.");
  expect(copy.keep).toBe("Keep");
  expect(copy.NEW_saved).toBe("Score review saved.");
  expect(copy.NEW_error).toBe("Could not save this score review. Try again.");
});
