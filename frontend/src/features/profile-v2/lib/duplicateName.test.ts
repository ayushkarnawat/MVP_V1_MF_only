import { describe, expect, it } from "vitest";
import { sameNameAs } from "./duplicateName";

describe("sameNameAs", () => {
  it("matches_ignoring_case_spaces_and_dots", () => {
    expect(sameNameAs(["Rahul Sharma", "Priya Sharma"], "  priya  sharma. ")).toBe("Priya Sharma");
    expect(sameNameAs(["Asha D'Souza"], "asha dsouza")).toBe("Asha D'Souza");
  });
  it("empty_is_not_a_match", () => {
    expect(sameNameAs(["Priya Sharma", ""], "  ")).toBeNull();
    expect(sameNameAs([""], "...")).toBeNull();
  });
  it("a_different_surname_is_not_a_match", () => {
    expect(sameNameAs(["Priya Sharma"], "Priya Shah")).toBeNull();
  });
});
