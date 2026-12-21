import { expect, it } from "vitest";
import { fixSteps } from "./steps";
const ctx = { memberName: "Asha Sharma", fundName: "Crest Mid Cap", registrar: "KFintech" as const, mfcLive: false };
it("uses FH nominee wording, neutral pronouns and four ordered steps", () => {
  const result = fixSteps("nominee_missing", ctx);
  expect(result.title).toBe("Add a nominee");
  expect(result.intro).toBe("Found in Asha's detailed CAS to 31 Oct: the nominee lines for this folio are empty. A nominee lets the units pass to the right person without legal paperwork.");
  expect(result.steps).toEqual([
    "Have the member's PAN and registered mobile ready (the OTP goes there).",
    "Open KFintech's investor service (Crest MF's registrar) and choose Nomination.",
    "Add the nominee's name, relationship, date of birth and share, then e-sign.",
    "A confirmation email follows within 3 working days.",
  ]);
  expect(result.links.map(link => link.label)).toEqual(["Open KFintech investor service"]);
});
it("offers MF Central only when live, names CAMS correctly and never invents a registrar", () => {
  expect(fixSteps("nominee_missing", { ...ctx, registrar: "CAMS", mfcLive: true }).links.map(link => link.label)).toEqual(["Open CAMS investor service", "Do it on MF Central"]);
  expect(fixSteps("nominee_missing", { ...ctx, registrar: null }).links).toEqual([]);
  expect(fixSteps("nominee_missing", { ...ctx, registrar: null }).steps.join(" ")).not.toMatch(/null|undefined/);
});
it("uses the FH missing-folio, KYC and contact advice without promises or gender", () => {
  expect(fixSteps("missing_from_statement", { ...ctx, fundName: "Beacon Liquid", registrar: "CAMS" }).steps).toEqual([
    "Request a CAS with the other email Asha may use, or",
    "Update this folio's email at Beacon MF's registrar (CAMS) so future statements include it, or",
    "If it was fully redeemed, upload a statement that shows it.",
  ]);
  expect(fixSteps("kyc_action", ctx).title).toBe("KYC on hold");
  expect(fixSteps("kyc_action", ctx).steps).toEqual(["Update the address proof with any KRA (CVL, NDML, CAMS KRA, KFintech KRA) or at the fund house."]);
  expect(fixSteps("contact_differs", ctx).steps).toEqual(["Update the email at the registrar so it matches the rest, or leave it if it is on purpose."]);
  for (const check of ["nominee_missing", "missing_from_statement", "kyc_action", "contact_differs", "units_differ", "nominee_unknown"]) {
    expect(JSON.stringify(fixSteps(check, ctx))).not.toMatch(/\b(?:her|his|should)\b|we will fix/i);
  }
});
