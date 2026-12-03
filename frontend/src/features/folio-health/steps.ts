import { folioHealthCopy as copy } from "./folioHealthCopy";
import type { FixContext, FixSteps } from "./types";
export function fixSteps(check: string, ctx: FixContext): FixSteps {
  const firstName = ctx.memberName.trim().split(/\s+/)[0];
  // The context has no fund-house field. Use the named mockup houses only; never infer others.
  const house = ctx.fundName === "Crest Mid Cap" ? "Crest MF" : ctx.fundName === "Beacon Liquid" ? "Beacon MF" : null;
  const links: FixSteps["links"] = [];
  // Mockups provide link labels but no verified destinations; null is the contract's unresolved-link state.
  if (ctx.registrar) links.push({ label: copy.registrarLink(ctx.registrar), kind: "registrar", href: null });
  if (ctx.mfcLive) links.push({ label: copy.mfcLink, kind: "mfcentral", href: null });
  if (check === "nominee_missing") return {
    title: copy.nomineeTitle, intro: copy.nomineeIntro(firstName),
    steps: [copy.nomineeReady, ctx.registrar && house ? copy.nomineeOpen(ctx.registrar, house) : copy.nomineeOpenUnknown, copy.nomineeDetails, copy.nomineeConfirmation], links,
  };
  if (check === "missing_from_statement") return {
    title: copy.missingTitle, intro: copy.missingLikely,
    steps: [copy.missingRequest(firstName), ctx.registrar && house ? copy.missingUpdate(house, ctx.registrar) : copy.missingUpdateUnknown, copy.missingRedeemed], links,
  };
  if (check === "kyc_action") return { title: copy.kycTitle, intro: copy.kycWarning, steps: [copy.kycUpdate], links: [] };
  if (check === "contact_differs") return { title: copy.contactTitle, intro: null, steps: [copy.contactUpdate], links };
  if (check === "units_differ") return { title: copy.unitsTitle, intro: null, steps: [copy.unitsUpdate], links: [] };
  return { title: copy.unknownTitleFallback, intro: null, steps: [copy.unknownStep], links: [] };
}
