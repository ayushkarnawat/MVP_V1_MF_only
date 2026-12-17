import { expect, it } from "vitest";
import { contactsCopy } from "./contactsCopy";

it("group_titles_match_the_approved_wording", () => {
  expect(contactsCopy.groupedTitles.distributors).toBe("Your distributors");
  expect(contactsCopy.groupedTitles.regulators).toBe("Regulators and complaints");
});
