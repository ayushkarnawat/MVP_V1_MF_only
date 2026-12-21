import { expect, it } from "vitest";
import { CONTACT_LINK_PARAMS, noteMeetingHref } from "./contactLinks";

it("opens the journal meeting composer with the contact", () => {
  expect(CONTACT_LINK_PARAMS).toEqual({ compose: "compose", contact: "contact" });
  expect(noteMeetingHref("c1")).toBe("/portfolio/mutual-funds/journal?compose=meeting&contact=c1");
  expect(noteMeetingHref("a&b")).toBe("/portfolio/mutual-funds/journal?compose=meeting&contact=a%26b");
});
