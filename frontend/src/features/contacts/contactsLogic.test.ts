import { describe, expect, it } from "vitest";
import { contactsCopy as copy } from "./contactsCopy";
import { escalationLine, mailtoHref, roleCounts, telHref, waHref } from "./contactsLogic";
import { fxContacts } from "./fixtures/contactsFixtures";

describe("contacts logic", () => {
  it("formats card and drawer escalation routes", () => {
    const steps = [{ kind: "amc" as const, name: "Alpha MF" }, { kind: "amc" as const, name: "Beacon MF" }, { kind: "regulator" as const, name: "AMFI" }];
    expect(escalationLine([steps[0], steps[2]], "card")).toBe("Alpha MF investor service, then AMFI");
    expect(escalationLine(steps, "drawer")).toBe("Alpha MF & Beacon MF investor service → AMFI");
    expect(escalationLine(fxContacts.contacts[2].escalation, "card")).toBe("Rao Advisory compliance officer, then SEBI SCORES");
    expect(escalationLine(fxContacts.contacts[2].escalation, "drawer")).toBe("Compliance officer → SEBI SCORES");
    expect(escalationLine(fxContacts.contacts[3].escalation, "card")).toBe("Insurer's grievance officer, then IRDAI Bima Bharosa");
    expect(escalationLine(fxContacts.contacts[4].escalation, "card")).toBe("Example Bank principal nodal officer, then RBI CMS");
    expect(escalationLine([], "card")).toBe("");
  });
  it("builds action URLs from full values and encodes email content", () => {
    expect(waHref("919876543210")).toBe("https://wa.me/919876543210");
    expect(telHref("+91 98765 43210")).toBe("tel:+919876543210");
    const url = mailtoHref({ to: "help@example.test", contact_name: "Rakesh Mehta", folios: [["10001/23", "Alpha MF"]] }, copy);
    expect(url.startsWith("mailto:help%40example.test?")).toBe(true);
    const params = new URLSearchParams(url.split("?")[1]);
    expect(params.get("subject")).toBe("Folio 10001/23: request for help");
    expect(params.get("body")).toContain("Alpha MF");
    expect(params.get("body")).toContain("10001/23");
    expect(params.get("body")).toContain("Rakesh Mehta");
  });
  it("counts roles, including zero-count roles", () => {
    expect(roleCounts(fxContacts.contacts)).toEqual({ all: 6, mf_distributor: 2, ria: 1, ca: 1, insurance_agent: 1, bank_rm: 1, stockbroker: 0, pms_aif: 0 });
  });
  it("keeps singular and plural copy exact", () => {
    expect(copy.suggestions(1)).toBe("1 distributor from your folios isn't in your contacts yet. We fill in their details from AMFI's public register.");
    expect(copy.suggestionMeta("ARN-445566", 1, ["Asha"])).toBe("ARN-445566 · 1 fund · Asha");
    expect(copy.filter("Stockbroker", 0)).toBe("Stockbroker");
  });
});
