import { expect, it } from "vitest";
import { BLOCKED_TEXT, DISCLAIMER_BANNER, DISCLAIMER_LINE_1, FACT_BECOMES_LONG, FACT_LOAD_ENDS, FACT_OLDEST_LOTS, FACT_REGULAR_TO_DIRECT, FACT_SAME_HOUSE, FACT_SIP, PLEDGES_NOT_CHECKED, STANDARD_LINE, WHAT_IF_COPY, WHAT_IF_ERRORS } from "./whatIfCopy";
it("pins the approved disclaimer separately from the search explanation", () => {
  expect(DISCLAIMER_LINE_1).toBe("This is a calculator, not a recommendation. You choose the funds and the returns.");
  expect(DISCLAIMER_BANNER).toBe(`${DISCLAIMER_LINE_1} Nothing here suggests what to buy or sell.`);
  expect(STANDARD_LINE).toBe("Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.");
});
it("copies every approved owner string verbatim", () => {
  expect(WHAT_IF_ERRORS).toEqual({
    sale_over_holding: "That's more than you can sell.", horizon_out_of_range: "Choose between 1 and 30 years.",
    split_not_100: "The split must add up to 100%.", too_many_buys: "Pick up to three funds.", cagr_out_of_range: "Enter a return between -20% and 30%.", member_required: "Choose a family member first.",
    nav_2018_missing: "We don't have this fund's value on 31 Jan 2018, so we can't work out the tax on these units.",
  });
  expect([WHAT_IF_COPY.pickMember, WHAT_IF_COPY.slabMissing, WHAT_IF_COPY.loading, WHAT_IF_COPY.error, WHAT_IF_COPY.retry, WHAT_IF_COPY.pdfDisabled]).toEqual([
    "Whose funds do you want to test?", "Set your tax slab to see the tax on debt fund gains.", "Working it out…", "We couldn't work this out.", "Try again", "Finish the comparison to download it.",
  ]);
});
it("keeps fact and blocked text in parity with the P3 plan", () => {
  expect([PLEDGES_NOT_CHECKED, FACT_OLDEST_LOTS, FACT_SIP, FACT_REGULAR_TO_DIRECT, FACT_SAME_HOUSE, FACT_LOAD_ENDS, FACT_BECOMES_LONG]).toEqual([
    "Pledges not checked: your statement doesn't show them.", "Taken from the oldest lots across {n} folios.", "An SIP of ₹{amount} runs on the {day}; future instalments are not part of this comparison",
    "Moving from a regular plan to the direct plan of the same fund is still a sale for tax.", "A switch inside the same fund house is still a sale for tax.", "Lot {n}: exit load ends in {d} days", "Lot {n}: becomes long-term in {d} days",
  ]);
  expect(BLOCKED_TEXT).toEqual({ elss_lock_in: "Lock-in till {date}", unknown_date: "Purchase date unknown", pledged: "Pledged (lien)", redemption_blocked: "Redemption not allowed", nav_2018_missing: "31 Jan 2018 NAV missing" });
});
