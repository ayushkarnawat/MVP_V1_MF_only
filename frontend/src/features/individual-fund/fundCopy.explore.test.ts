import { expect, it } from "vitest";
import { FUND_FRAME_COPY, heldByLine, notHeldLine } from "./fundCopy";

it("explore_frame_copy_matches_the_contract", () => {
  expect(FUND_FRAME_COPY).toEqual({
    explore: "Explore",
    backToExplore: "Back to Explore",
    familyNotHeld: "Not held by anyone in your family",
    familyCombined: "View Family Combined",
    exploreNotFound: "We couldn't find this fund. The link may be wrong.",
  });
  expect(notHeldLine()).toBe("Not held by anyone in your family");
  expect(notHeldLine("Dev Rao")).toBe("Not held by Dev Rao");
  expect(heldByLine(["ASHA RAO", "Meera Rao"])).toBe("Held by ASHA RAO, Meera Rao.");
});
